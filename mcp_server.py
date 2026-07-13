from mcp.server.fastmcp import FastMCP
import os
import base64

# DESIGN INTENT: We use an MCP (Model Context Protocol) Server to expose the local documents.
# Why? Instead of hardcoding document reading logic directly into the agents or pipeline, 
# MCP cleanly isolates data fetching. It ensures the agents only have access to exactly 
# the evidence explicitly provided in the 'documents' directory, reinforcing the 
# "self-detector" nature of the tool (user's own documents).

# Create the MCP server
mcp = FastMCP("Evidence Document Server")

# Directory containing the evidence documents
DOCUMENTS_DIR = os.path.join(os.path.dirname(__file__), "documents")

@mcp.tool()
def list_documents() -> list[str]:
    """List all available documents in the documents folder."""
    if not os.path.exists(DOCUMENTS_DIR):
        return []
    return [f for f in os.listdir(DOCUMENTS_DIR) if os.path.isfile(os.path.join(DOCUMENTS_DIR, f))]

@mcp.tool()
def read_document(filename: str) -> str:
    """Read a document and return its content as base64.
    
    Args:
        filename: The name of the file to read from the documents folder.
    """
    if not os.path.exists(DOCUMENTS_DIR):
        raise ValueError(f"Documents directory {DOCUMENTS_DIR} not found.")
        
    filepath = os.path.join(DOCUMENTS_DIR, filename)
    if not os.path.isfile(filepath):
        raise ValueError(f"File {filename} not found in documents directory.")
        
    # We return base64 encoded bytes so the upstream parser can handle PDFs natively
    # without trying to send raw binary streams over MCP.
    with open(filepath, "rb") as f:
        file_bytes = f.read()
        
    return base64.b64encode(file_bytes).decode('utf-8')

if __name__ == "__main__":
    # When run directly, start the stdio server
    mcp.run()
