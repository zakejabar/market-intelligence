"""
AMI Agent - LangGraph workflow for market intelligence
"""
import asyncio
from typing import TypedDict, List, Dict
from langgraph.graph import StateGraph, END
from app.tools import extract_prices_from_search, generate_with_groq
from app.storage import save_job, update_progress


# ============================================================================
# STATE DEFINITION
# ============================================================================

class AgentState(TypedDict):
    """State that flows through the agent workflow"""
    # Job metadata
    job_id: str
    status: str  # "processing", "completed", "failed"
    
    # Input data
    items: List[Dict]  # [{"name": str, "supplier": str, "po_price": float}]
    
    # Research phase
    market_research: Dict[str, Dict]  # item_name -> {prices, sources, avg, min, max}
    
    # Audit phase
    audit_results: List[Dict]  # [{item, supplier, po_price, market_avg, gap, status, savings}]
    
    # Reporter phase
    overall_report: str  # AI-generated summary
    
    # Negotiator phase
    negotiation_drafts: Dict[str, str]  # item_name -> draft_text
    
    # Progress tracking
    research_progress: int  # 0-100
    audit_progress: int  # 0-100
    report_progress: int  # 0-100
    negotiate_progress: int  # 0-100
    
    # Error handling
    errors: List[str]
    failed_items: List[str]


# ============================================================================
# NODE IMPLEMENTATIONS
# ============================================================================

async def researcher_node(state: AgentState) -> AgentState:
    """
    Node 1: Research market prices for all items
    - Searches Tavily for each item
    - Scrapes product pages
    - Extracts and normalizes prices
    """
    print(f"[RESEARCHER] Starting research for {len(state['items'])} items...")
    
    market_research = {}
    total_items = len(state["items"])
    
    for idx, item in enumerate(state["items"]):
        item_name = item["name"]
        print(f"[RESEARCHER] Researching: {item_name} ({idx+1}/{total_items})")
        
        try:
            # Extract prices from search results
            research_data = await extract_prices_from_search(item_name)
            
            if research_data["sample_size"] > 0:
                market_research[item_name] = research_data
                print(f"[RESEARCHER] ✓ Found {research_data['sample_size']} prices for {item_name}")
            else:
                state["failed_items"].append(item_name)
                state["errors"].append(f"No prices found for {item_name}")
                print(f"[RESEARCHER] ✗ No prices found for {item_name}")
        
        except Exception as e:
            state["failed_items"].append(item_name)
            state["errors"].append(f"Research failed for {item_name}: {str(e)}")
            print(f"[RESEARCHER] ✗ Error researching {item_name}: {e}")
        
        # Update progress
        progress = int(((idx + 1) / total_items) * 100)
        state["research_progress"] = progress
        update_progress(state["job_id"], "research", progress)
        
        # Rate limiting: avoid overwhelming APIs
        if idx < total_items - 1:
            await asyncio.sleep(0.5)  # 500ms delay between requests
    
    state["market_research"] = market_research
    save_job(state["job_id"], state)
    print(f"[RESEARCHER] Complete! Researched {len(market_research)}/{total_items} items")
    
    return state


async def auditor_node(state: AgentState) -> AgentState:
    """
    Node 2: Audit PO prices against market research
    - Compares PO price vs market average
    - Calculates price gap percentage
    - Flags overpriced items
    """
    print("[AUDITOR] Starting price audit...")
    
    audit_results = []
    total_items = len(state["items"])
    
    for idx, item in enumerate(state["items"]):
        item_name = item["name"]
        supplier = item["supplier"]
        po_price = item["po_price"]
        
        # Skip items that failed research
        if item_name in state["failed_items"]:
            continue
        
        market_data = state["market_research"].get(item_name)
        if not market_data:
            continue
        
        market_avg = market_data["avg_price"]
        market_min = market_data["min_price"]
        market_max = market_data["max_price"]
        
        # Calculate price gap
        price_gap = po_price - market_avg
        price_gap_pct = (price_gap / market_avg) * 100 if market_avg > 0 else 0
        
        # Determine status
        if price_gap_pct > 10:
            status = "overpriced"
        elif price_gap_pct < -10:
            status = "underpriced"
        else:
            status = "fair"
        
        audit_results.append({
            "item": item_name,
            "supplier": supplier,
            "po_price": po_price,
            "market_avg": market_avg,
            "market_min": market_min,
            "market_max": market_max,
            "price_gap": price_gap,
            "price_gap_pct": price_gap_pct,
            "status": status,
            "savings_potential": max(0, price_gap),
            "sources": market_data["sources"][:3],  # Top 3 sources
            "sample_size": market_data["sample_size"]
        })
        
        print(f"[AUDITOR] {item_name}: {status.upper()} ({price_gap_pct:+.1f}%)")
        
        # Update progress
        progress = int(((idx + 1) / total_items) * 100)
        state["audit_progress"] = progress
        update_progress(state["job_id"], "audit", progress)
    
    state["audit_results"] = audit_results
    save_job(state["job_id"], state)
    
    overpriced_count = len([r for r in audit_results if r["status"] == "overpriced"])
    print(f"[AUDITOR] Complete! Found {overpriced_count} overpriced items")
    
    return state


async def reporter_node(state: AgentState) -> AgentState:
    """
    Node 3: Generate AI summary report
    - Analyzes audit results
    - Generates human-readable insights
    - Suggests actions
    """
    print("[REPORTER] Generating AI report...")
    
    state["report_progress"] = 25
    update_progress(state["job_id"], "report", 25)
    
    # Prepare context for LLM
    total_items = len(state["audit_results"])
    overpriced_items = [r for r in state["audit_results"] if r["status"] == "overpriced"]
    total_savings = sum(r["savings_potential"] for r in overpriced_items)
    
    # Group by supplier
    supplier_analysis = {}
    for result in overpriced_items:
        supplier = result["supplier"]
        if supplier not in supplier_analysis:
            supplier_analysis[supplier] = {
                "items": [],
                "total_savings": 0,
                "avg_markup": 0
            }
        supplier_analysis[supplier]["items"].append(result["item"])
        supplier_analysis[supplier]["total_savings"] += result["savings_potential"]
    
    # Calculate average markup per supplier
    for supplier, data in supplier_analysis.items():
        supplier_items = [r for r in overpriced_items if r["supplier"] == supplier]
        data["avg_markup"] = sum(r["price_gap_pct"] for r in supplier_items) / len(supplier_items)
    
    state["report_progress"] = 50
    update_progress(state["job_id"], "report", 50)
    
    # Build LLM prompt
    prompt = f"""You are a procurement analyst. Based on the following audit results, write a concise executive summary for the purchasing manager.

**Audit Results:**
- Total items analyzed: {total_items}
- Overpriced items: {len(overpriced_items)}
- Total potential savings: Rp {total_savings:,.0f}

**Top 3 Overpriced Items:**
{format_top_items(overpriced_items[:3])}

**Supplier Analysis:**
{format_supplier_analysis(supplier_analysis)}

**Instructions:**
1. Start with an emoji and a clear headline
2. Summarize the key findings (2-3 sentences)
3. Highlight top savings opportunities
4. Provide specific, actionable recommendations
5. Use Indonesian Rupiah (Rp) for currency
6. Keep it under 300 words
7. Use bullet points and emojis for readability

Write in a professional but friendly tone."""
    
    state["report_progress"] = 75
    update_progress(state["job_id"], "report", 75)
    
    # Generate report with Groq
    report = await generate_with_groq(prompt, temperature=0.7)
    
    state["overall_report"] = report
    state["report_progress"] = 100
    update_progress(state["job_id"], "report", 100)
    save_job(state["job_id"], state)
    
    print("[REPORTER] Report generated successfully!")
    
    return state


async def negotiator_node(state: AgentState) -> AgentState:
    """
    Node 4: Generate negotiation drafts
    - Creates email/message drafts for overpriced items
    - References market data
    - Professional and persuasive tone
    """
    print("[NEGOTIATOR] Generating negotiation drafts...")
    
    negotiation_drafts = {}
    overpriced_items = [r for r in state["audit_results"] if r["status"] == "overpriced"]
    total = len(overpriced_items)
    
    if total == 0:
        print("[NEGOTIATOR] No overpriced items, skipping...")
        state["negotiate_progress"] = 100
        state["status"] = "completed"
        save_job(state["job_id"], state)
        return state
    
    for idx, item in enumerate(overpriced_items):
        print(f"[NEGOTIATOR] Drafting for: {item['item']} ({idx+1}/{total})")
        
        # Build prompt for negotiation draft
        prompt = f"""Write a professional, polite negotiation email to a supplier in Indonesian.

**Context:**
- Item: {item['item']}
- Current PO Price: Rp {item['po_price']:,.0f}
- Market Average: Rp {item['market_avg']:,.0f}
- Price Gap: {item['price_gap_pct']:.1f}% above market
- Sample Size: {item['sample_size']} sources

**Market Sources:**
{chr(10).join(f"- {url}" for url in item['sources'])}

**Instructions:**
1. Start with a polite greeting
2. Reference the specific item and current price
3. Present market research findings professionally
4. Request a price review/adjustment
5. Maintain a collaborative tone (not accusatory)
6. End with appreciation and next steps
7. Keep it under 200 words
8. Use formal Indonesian business language

Subject line should be: "Permintaan Review Harga - {item['item']}"
"""
        
        draft = await generate_with_groq(prompt, temperature=0.6)
        negotiation_drafts[item["item"]] = draft
        
        # Update progress
        progress = int(((idx + 1) / total) * 100)
        state["negotiate_progress"] = progress
        update_progress(state["job_id"], "negotiate", progress)
        
        # Rate limiting
        if idx < total - 1:
            await asyncio.sleep(0.3)
    
    state["negotiation_drafts"] = negotiation_drafts
    state["status"] = "completed"
    state["negotiate_progress"] = 100
    save_job(state["job_id"], state)
    
    print(f"[NEGOTIATOR] Complete! Generated {len(negotiation_drafts)} drafts")
    
    return state


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def format_top_items(items: List[Dict]) -> str:
    """Format top overpriced items for LLM prompt"""
    lines = []
    for i, item in enumerate(items, 1):
        lines.append(
            f"{i}. {item['item']}: PO Rp {item['po_price']:,.0f} vs Market Rp {item['market_avg']:,.0f} "
            f"({item['price_gap_pct']:+.1f}%, save Rp {item['savings_potential']:,.0f})"
        )
    return "\n".join(lines)


def format_supplier_analysis(supplier_data: Dict) -> str:
    """Format supplier analysis for LLM prompt"""
    lines = []
    for supplier, data in sorted(supplier_data.items(), key=lambda x: x[1]["total_savings"], reverse=True):
        lines.append(
            f"- {supplier}: {len(data['items'])} overpriced items, "
            f"Rp {data['total_savings']:,.0f} potential savings, "
            f"{data['avg_markup']:.1f}% avg markup"
        )
    return "\n".join(lines) if lines else "No supplier issues found"


# ============================================================================
# WORKFLOW DEFINITION
# ============================================================================

# Build the graph
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("research", researcher_node)
workflow.add_node("audit", auditor_node)
workflow.add_node("reporter", reporter_node)
workflow.add_node("negotiate", negotiator_node)

# Define edges (linear flow)
workflow.set_entry_point("research")
workflow.add_edge("research", "audit")
workflow.add_edge("audit", "reporter")
workflow.add_edge("reporter", "negotiate")
workflow.add_edge("negotiate", END)

# Compile the workflow
agent_app = workflow.compile()

print("[AGENT] LangGraph workflow compiled successfully!")
