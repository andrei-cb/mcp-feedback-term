#!/usr/bin/env python3
"""
MCP Feedback Server - Runs in terminal to handle feedback requests from agents
"""

import json
import sys
import signal
from datetime import datetime
import socket
import threading

class FeedbackServer:
    def __init__(self, host='localhost', port=9876):
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        
    def start_socket_server(self):
        """Start the socket server to receive feedback requests"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.settimeout(1.0)  # Add timeout to make it responsive to Ctrl+C
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True
        
        print(f"\n{'='*60}")
        print(f"🚀 Feedback Server started on {self.host}:{self.port}")
        print(f"{'='*60}")
        print("Waiting for agent connections...\n")
        
        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                threading.Thread(target=self.handle_client, args=(client_socket,)).start()
            except socket.timeout:
                continue  # Timeout allows checking self.running periodically
            except Exception as e:
                if self.running:
                    print(f"Error accepting connection: {e}")
                break
                    
    def handle_client(self, client_socket):
        """Handle a single client connection"""
        try:
            # Receive data from client
            data = b""
            while True:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                data += chunk
                if b'\n\n' in data:  # End of message marker
                    break
                    
            request = json.loads(data.decode('utf-8'))
            
            # Display the agent's work summary
            print(f"\n{'='*60}")
            print(f"📝 AGENT REQUEST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*60}")
            print(f"\nWork Summary:")
            print(f"{request.get('work_summary', 'No summary provided')}")
            
            if request.get('question'):
                print(f"\nAgent's Question:")
                print(f"{request['question']}")
            
            print(f"\n{'='*60}")
            
            # Get user feedback - simple line by line input with explicit prompt handling
            print("📌 Your Feedback (press Enter with empty line to send):")
            feedback_lines = []
            
            while True:
                try:
                    line = input("> ")
                    if line.strip() == "":  # Empty line terminates input
                        break
                    feedback_lines.append(line)
                except (EOFError, KeyboardInterrupt):
                    break
            
            feedback = "\n".join(feedback_lines).strip() if feedback_lines else ""
            
            # Send response back to client
            response = {
                'feedback': feedback if feedback else None,
                'continue': True,
                'timestamp': datetime.now().isoformat()
            }
            
            client_socket.send(json.dumps(response).encode('utf-8'))
            
            if feedback:
                print(f"✅ Feedback sent to agent: '{feedback}'")
            else:
                print("✅ Agent approved to continue")
                
        except Exception as e:
            print(f"Error handling client: {e}")
            error_response = {'error': str(e), 'continue': False}
            try:
                client_socket.send(json.dumps(error_response).encode('utf-8'))
            except:
                pass
        finally:
            client_socket.close()
            
    def stop(self):
        """Stop the socket server"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()

# Create and run the feedback server
feedback_server = FeedbackServer()

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\nShutting down feedback server...")
    feedback_server.stop()
    sys.exit(0)

def main():
    """Main function to run the feedback server"""
    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        feedback_server.start_socket_server()
    except KeyboardInterrupt:
        print("\n\nShutting down feedback server...")
        feedback_server.stop()
    finally:
        print("Server stopped.")

if __name__ == "__main__":
    main()
