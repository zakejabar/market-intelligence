# AMI Agent - n8n Implementation (Hybrid Architecture)

This folder contains the **n8n workflow** version of the AMI Agent. This demonstrates a "Dual-Implementation" strategy:
1. **Python/LangGraph**: For complex, stateful, production-grade logic.
2. **n8n (Low-Code)**: For rapid prototyping and visual workflow management.

## 🚀 How to Import

1. **Install n8n**:
   ```bash
   npm install n8n -g
   n8n start
   ```

2. **Open n8n**: Go to `http://localhost:5678`

3. **Import Workflow**:
   - Click **Add Workflow**
   - Click the **three dots (...)** in the top right -> **Import from File**
   - Select `ami_workflow.json` from this folder.

## 🔑 Environment Variables

You need to set these credentials in n8n (or replace them in the nodes):
1. `TAVILY_API_KEY`
2. `GROQ_API_KEY`

## 🔄 Workflow Logic
1. **Webhook**: Receives CSV data
2. **Analysis**: Searches market prices via Tavily
3. **AI Reasoning**: Uses Groq LLM to analyze gaps
4. **Response**: Returns JSON compatible with the frontend

This demonstrates versatility in using both **Code** and **No-Code** tools for AI Engineering.
