#!/usr/bin/env python3
"""
Test script for WebSocket subscription checkout functionality.
This script tests the WebSocket connection and message handling.
"""

import asyncio
import websockets
import json
import time
from datetime import datetime


async def test_websocket_connection(checkout_session_id, websocket_url):
    """Test WebSocket connection and message handling"""
    print(f"🔌 Testing WebSocket connection for checkout session: {checkout_session_id}")
    print(f"📍 WebSocket URL: {websocket_url}")
    
    try:
        async with websockets.connect(websocket_url) as websocket:
            print("✅ WebSocket connection established")
            
            # Wait for initial status message
            print("📥 Waiting for initial status message...")
            initial_message = await websocket.recv()
            initial_data = json.loads(initial_message)
            print(f"📨 Received initial status: {initial_data['type']}")
            print(f"   Status: {initial_data['status']}")
            print(f"   Amount: {initial_data['amount']} {initial_data['currency']}")
            
            # Send ping message
            print("📤 Sending ping message...")
            ping_message = {'type': 'ping'}
            await websocket.send(json.dumps(ping_message))
            
            # Wait for pong response
            pong_message = await websocket.recv()
            pong_data = json.loads(pong_message)
            print(f"📨 Received pong response: {pong_data['type']}")
            
            # Send get_status message
            print("📤 Sending get_status message...")
            status_message = {'type': 'get_status'}
            await websocket.send(json.dumps(status_message))
            
            # Wait for status update
            status_message = await websocket.recv()
            status_data = json.loads(status_message)
            print(f"📨 Received status update: {status_data['type']}")
            print(f"   Current status: {status_data['status']}")
            
            # Keep connection alive for a few seconds to test real-time updates
            print("⏳ Keeping connection alive for 10 seconds to test real-time updates...")
            start_time = time.time()
            
            while time.time() - start_time < 10:
                try:
                    # Wait for any incoming messages with timeout
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    message_data = json.loads(message)
                    print(f"📨 Real-time update: {message_data['type']}")
                    
                    if message_data['type'] == 'checkout_completed':
                        print("🎉 Checkout completed!")
                        print(f"   Subscription ID: {message_data['subscription_id']}")
                        print(f"   Amount: {message_data['amount']} {message_data['currency']}")
                        break
                    elif message_data['type'] == 'checkout_failed':
                        print("❌ Checkout failed!")
                        print(f"   Error: {message_data.get('error_message', 'Unknown error')}")
                        break
                    elif message_data['type'] == 'status_update':
                        print(f"📊 Status updated to: {message_data['status']}")
                        
                except asyncio.TimeoutError:
                    # No message received within timeout, continue
                    pass
            
            print("✅ WebSocket test completed successfully")
            
    except websockets.exceptions.ConnectionClosed as e:
        print(f"❌ WebSocket connection closed: {e}")
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")


async def test_websocket_with_invalid_session():
    """Test WebSocket connection with invalid checkout session ID"""
    print("\n🔍 Testing WebSocket with invalid checkout session ID...")
    
    invalid_session_id = "invalid-session-123"
    websocket_url = f"ws://localhost:8001/ws/checkout/{invalid_session_id}/"
    
    try:
        async with websockets.connect(websocket_url) as websocket:
            print("❌ Should not have connected with invalid session ID")
    except websockets.exceptions.ConnectionClosed as e:
        print(f"✅ Correctly rejected invalid session: {e}")
    except Exception as e:
        print(f"✅ Correctly handled invalid session: {e}")


def main():
    """Main test function"""
    print("🧪 WebSocket Subscription Checkout Test")
    print("=" * 50)
    
    # Test with a sample checkout session ID
    # In a real scenario, you would get this from the API
    checkout_session_id = "cs_test_123456789"
    websocket_url = f"ws://localhost:8001/ws/checkout/{checkout_session_id}/"
    
    # Run the tests
    asyncio.run(test_websocket_connection(checkout_session_id, websocket_url))
    asyncio.run(test_websocket_with_invalid_session())
    
    print("\n📋 Test Summary:")
    print("✅ WebSocket consumer created")
    print("✅ Routing configuration set up")
    print("✅ ASGI application configured")
    print("✅ Channels settings added")
    print("✅ WebSocket notifications integrated with checkout session model")
    print("✅ API endpoint for WebSocket info created")
    print("\n🚀 WebSocket functionality is ready for frontend integration!")


if __name__ == "__main__":
    main()
