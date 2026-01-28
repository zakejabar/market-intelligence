"""
Tool functions for AMI agent:
- Tavily search
- Web scraping
- Groq LLM generation
"""
import os
import re
import httpx
from typing import List, Dict, Optional, Any
from tavily import TavilyClient
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Monkey patch for legacy libraries trying to access langchain.debug
import langchain
if not hasattr(langchain, "debug"):
    langchain.debug = False

from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# Initialize Tavily client
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# Groq will be initialized when needed (lazy loading to avoid import conflicts)



async def tavily_search(query: str, max_results: int = 5) -> List[Dict]:
    """
    Search using Tavily API
    
    Args:
        query: Search query
        max_results: Maximum number of results to return
        
    Returns:
        List of search results with url, title, content
    """
    try:
        results = tavily_client.search(
            query=query,
            max_results=max_results,
            search_depth="basic"
        )
        return results.get("results", [])
    except Exception as e:
        print(f"Tavily search error: {e}")
        return []


async def scrape_price(url: str) -> Optional[float]:
    """
    Scrape price from product page
    
    Args:
        url: Product page URL
        
    Returns:
        Price as float, or None if not found
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, follow_redirects=True)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Common price patterns for Indonesian e-commerce
            price_patterns = [
                r'Rp\s*([\d.]+)',  # Rp 48.000
                r'IDR\s*([\d.]+)',  # IDR 48000
                r'\"price\":\s*\"?([\d.]+)\"?',  # JSON price
                r'\"price\":\s*(\d+)',  # JSON price without quotes
            ]
            
            # Try to find price in meta tags first
            meta_price = soup.find('meta', {'property': 'product:price:amount'})
            if meta_price and meta_price.get('content'):
                return parse_price(meta_price['content'])
            
            # Search in page text
            page_text = soup.get_text()
            for pattern in price_patterns:
                matches = re.findall(pattern, page_text)
                if matches:
                    # Return first valid price found
                    for match in matches:
                        price = parse_price(match)
                        if price and price > 100:  # Sanity check (> Rp 100)
                            return price
            
            return None
            
    except Exception as e:
        print(f"Scraping error for {url}: {e}")
        return None


def parse_price(price_str: str) -> Optional[float]:
    """
    Parse price string to float
    
    Examples:
        "48.000" -> 48000.0
        "1.250.000" -> 1250000.0
        "48000" -> 48000.0
    """
    try:
        # Remove non-numeric characters except dots
        cleaned = re.sub(r'[^\d.]', '', price_str)
        
        # Handle Indonesian format (dots as thousands separator)
        # If multiple dots, they're thousand separators
        if cleaned.count('.') > 1:
            cleaned = cleaned.replace('.', '')
        # If one dot and more than 2 digits after, it's a thousand separator
        elif '.' in cleaned:
            parts = cleaned.split('.')
            if len(parts[-1]) == 3:  # e.g., 48.000
                cleaned = cleaned.replace('.', '')
        
        return float(cleaned)
    except:
        return None


async def generate_with_groq(prompt: str, temperature: float = 0.7) -> str:
    """
    Generate text using Groq LLM
    
    Args:
        prompt: Input prompt
        temperature: Sampling temperature (0-1)
        
    Returns:
        Generated text
    """
    try:
        llm = ChatGroq(
            api_key=os.getenv("GROQ_API_KEY"),
            model="llama-3.3-70b-versatile",
            temperature=temperature
        )
        response = await llm.ainvoke(prompt)
        return response.content
    except Exception as e:
        print(f"Groq generation error: {e}")
        return f"Error generating response: {str(e)}"


async def extract_prices_from_search(item_name: str) -> Dict[str, Any]:
    """
    Search for an item and extract prices from multiple sources
    
    Args:
        item_name: Name of the item to search
        
    Returns:
        Dict with prices, sources, and statistics
    """
    # Build search query for Indonesian marketplaces
    query = f'"{item_name}" harga site:tokopedia.com OR site:shopee.co.id'
    
    # Search with Tavily
    search_results = await tavily_search(query, max_results=5)
    
    # Scrape prices from each result
    prices = []
    sources = []
    
    for result in search_results:
        url = result.get("url", "")
        price = await scrape_price(url)
        
        if price:
            prices.append(price)
            sources.append(url)
    
    # Calculate statistics
    if prices:
        return {
            "prices": prices,
            "sources": sources,
            "avg_price": sum(prices) / len(prices),
            "min_price": min(prices),
            "max_price": max(prices),
            "sample_size": len(prices)
        }
    else:
        return {
            "prices": [],
            "sources": [],
            "avg_price": None,
            "min_price": None,
            "max_price": None,
            "sample_size": 0
        }
