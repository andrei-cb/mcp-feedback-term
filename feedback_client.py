#!/usr/bin/env python3
"""
MCP Client - Provides interactive_feedback tool for agents to connect to the feedback server
"""

import asyncio
import json
import socket
import sys

# MCP server using stdio
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import mcp.types as types

# MCP Client Server for agent interaction
server = Server("feedback-client")

@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """List available tools for the MCP client"""
    return [
        Tool(
            name="interactive_feedback",
            description="Request feedback from the user about work completed so far",
            inputSchema={
                "type": "object",
                "properties": {
                    "work_summary": {
                        "type": "string",
                        "description": "Summary of the work completed so far"
                    },
                    "question": {
                        "type": "string",
                        "description": "Optional specific question to ask the user"
                    }
                },
                "required": ["work_summary"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str,
    arguments: dict
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool calls from the agent"""
    
    if name == "interactive_feedback":
        work_summary = arguments.get("work_summary", "")
        question = arguments.get("question", "")
        
        try:
            # Connect to the feedback server
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('localhost', 9876))
            
            # Send request
            request = {
                'work_summary': work_summary,
                'question': question
            }
            client_socket.send(json.dumps(request).encode('utf-8') + b'\n\n')
            
            # Receive response
            response_data = client_socket.recv(4096)
            response = json.loads(response_data.decode('utf-8'))
            client_socket.close()
            
            if response.get('error'):
                return [TextContent(
                    type="text",
                    text=f"Error: {response['error']}"
                )]
            
            feedback = response.get('feedback')
            if feedback:
                return [TextContent(
                    type="text",
                    text=f"User feedback: {feedback}"
                )]
            else:
                return [TextContent(
                    type="text",
                    text="User approved. Continue with the task."
                )]
                
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Failed to connect to feedback server: {str(e)}. Make sure the server is running with 'python feedback_server.py'."
            )]
    
    raise ValueError(f"Unknown tool: {name}")

async def main():
    # Run MCP client
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="feedback-client",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())
