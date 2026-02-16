"use client"

import React, { useState } from 'react'
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { CheckoutWebSocket } from '@/components/CheckoutWebSocket'
import { CreditCard, CheckCircle, XCircle } from 'lucide-react'

export default function CheckoutExamplePage() {
  const [checkoutSessionId, setCheckoutSessionId] = useState('cs_test_123456789')
  const [showWebSocket, setShowWebSocket] = useState(false)
  const [completionStatus, setCompletionStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [subscriptionId, setSubscriptionId] = useState<string>('')
  const [errorMessage, setErrorMessage] = useState<string>('')

  const handleComplete = (subscriptionId: string) => {
    setCompletionStatus('success')
    setSubscriptionId(subscriptionId)
    setErrorMessage('')
  }

  const handleError = (error: string) => {
    setCompletionStatus('error')
    setErrorMessage(error)
    setSubscriptionId('')
  }

  const startCheckout = () => {
    setShowWebSocket(true)
    setCompletionStatus('idle')
    setSubscriptionId('')
    setErrorMessage('')
  }

  const resetCheckout = () => {
    setShowWebSocket(false)
    setCompletionStatus('idle')
    setSubscriptionId('')
    setErrorMessage('')
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="container mx-auto px-4 max-w-4xl">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Subscription Checkout with WebSocket
          </h1>
          <p className="text-gray-600">
            Real-time payment status updates using WebSocket connections
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Column - Checkout Form */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CreditCard className="w-5 h-5" />
                  Checkout Configuration
                </CardTitle>
                <CardDescription>
                  Configure the checkout session and start the payment process
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="session-id">Checkout Session ID</Label>
                  <Input
                    id="session-id"
                    value={checkoutSessionId}
                    onChange={(e) => setCheckoutSessionId(e.target.value)}
                    placeholder="Enter checkout session ID"
                  />
                </div>

                <div className="flex gap-2">
                  <Button 
                    onClick={startCheckout}
                    disabled={!checkoutSessionId.trim() || showWebSocket}
                    className="flex-1"
                  >
                    Start Checkout
                  </Button>
                  {showWebSocket && (
                    <Button 
                      variant="outline" 
                      onClick={resetCheckout}
                    >
                      Reset
                    </Button>
                  )}
                </div>

                {completionStatus !== 'idle' && (
                  <div className="p-4 rounded-lg border">
                    {completionStatus === 'success' ? (
                      <div className="flex items-center gap-2 text-green-700">
                        <CheckCircle className="w-5 h-5" />
                        <div>
                          <p className="font-medium">Payment Completed!</p>
                          <p className="text-sm">Subscription ID: {subscriptionId}</p>
                        </div>
                      </div>
                    ) : (
                      <div className="flex items-center gap-2 text-red-700">
                        <XCircle className="w-5 h-5" />
                        <div>
                          <p className="font-medium">Payment Failed</p>
                          <p className="text-sm">{errorMessage}</p>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Features</CardTitle>
                <CardDescription>
                  What this WebSocket implementation provides
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">Real-time</Badge>
                    <span className="text-sm">Instant status updates</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">Auto-reconnect</Badge>
                    <span className="text-sm">Handles connection drops</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">Progress tracking</Badge>
                    <span className="text-sm">Visual payment progress</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">Error handling</Badge>
                    <span className="text-sm">Graceful error management</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">Health checks</Badge>
                    <span className="text-sm">Connection monitoring</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Right Column - WebSocket Component */}
          <div className="space-y-6">
            {showWebSocket ? (
              <CheckoutWebSocket
                checkoutSessionId={checkoutSessionId}
                onComplete={handleComplete}
                onError={handleError}
              />
            ) : (
              <Card className="h-full flex items-center justify-center">
                <CardContent className="text-center py-12">
                  <CreditCard className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-gray-900 mb-2">
                    Ready to Start
                  </h3>
                  <p className="text-gray-600 mb-4">
                    Enter a checkout session ID and click "Start Checkout" to begin
                  </p>
                  <Badge variant="outline">WebSocket Component</Badge>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader>
                <CardTitle>Message Types</CardTitle>
                <CardDescription>
                  WebSocket messages sent during checkout
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="font-medium">initial_status</span>
                    <Badge variant="outline" className="text-xs">Connect</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-medium">status_update</span>
                    <Badge variant="outline" className="text-xs">Progress</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-medium">checkout_completed</span>
                    <Badge variant="outline" className="text-xs">Success</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-medium">checkout_failed</span>
                    <Badge variant="outline" className="text-xs">Error</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-medium">pong</span>
                    <Badge variant="outline" className="text-xs">Health</Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Documentation Section */}
        <Card className="mt-8">
          <CardHeader>
            <CardTitle>Implementation Details</CardTitle>
            <CardDescription>
              How the WebSocket checkout system works
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h4 className="font-medium mb-2">Backend Components</h4>
                <ul className="space-y-1 text-sm text-gray-600">
                  <li>• WebSocket Consumer (core/consumers.py)</li>
                  <li>• Routing Configuration (core/routing.py)</li>
                  <li>• ASGI Application (backend/asgi.py)</li>
                  <li>• Model Integration (core/models.py)</li>
                  <li>• API Endpoint (core/views.py)</li>
                </ul>
              </div>
              <div>
                <h4 className="font-medium mb-2">Frontend Features</h4>
                <ul className="space-y-1 text-sm text-gray-600">
                  <li>• Real-time status updates</li>
                  <li>• Automatic reconnection</li>
                  <li>• Progress visualization</li>
                  <li>• Error handling</li>
                  <li>• Connection health monitoring</li>
                </ul>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
