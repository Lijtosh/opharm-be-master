"use client"

import React, { useEffect, useState, useRef } from 'react'
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { CheckCircle, XCircle, Clock, Wifi, WifiOff, AlertCircle } from 'lucide-react'

interface CheckoutSession {
  checkout_session_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'expired'
  action_type: 'upgrade' | 'renewal'
  amount: string
  currency: string
  expires_at: string
  created_at: string
}

interface WebSocketMessage {
  type: 'initial_status' | 'status_update' | 'checkout_completed' | 'checkout_failed' | 'pong' | 'error'
  checkout_session_id?: string
  status?: string
  amount?: string
  currency?: string
  subscription_id?: string
  tenant_id?: string
  error_code?: string
  error_message?: string
  timestamp?: string
  details?: Record<string, any>
}

interface CheckoutWebSocketProps {
  checkoutSessionId: string
  onComplete?: (subscriptionId: string) => void
  onError?: (error: string) => void
}

export function CheckoutWebSocket({ 
  checkoutSessionId, 
  onComplete, 
  onError 
}: CheckoutWebSocketProps) {
  const [status, setStatus] = useState<'connecting' | 'connected' | 'disconnected' | 'error'>('connecting')
  const [checkoutData, setCheckoutData] = useState<CheckoutSession | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState(0)
  const [lastMessage, setLastMessage] = useState<string>('')
  const websocketRef = useRef<WebSocket | null>(null)
  const reconnectAttemptsRef = useRef(0)
  const maxReconnectAttempts = 5

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800 border-green-200'
      case 'failed':
        return 'bg-red-100 text-red-800 border-red-200'
      case 'processing':
        return 'bg-blue-100 text-blue-800 border-blue-200'
      case 'expired':
        return 'bg-gray-100 text-gray-800 border-gray-200'
      default:
        return 'bg-yellow-100 text-yellow-800 border-yellow-200'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4" />
      case 'failed':
        return <XCircle className="w-4 h-4" />
      case 'processing':
        return <Clock className="w-4 h-4" />
      case 'expired':
        return <AlertCircle className="w-4 h-4" />
      default:
        return <Clock className="w-4 h-4" />
    }
  }

  const connectWebSocket = async () => {
    try {
      // Get WebSocket connection info from API
      const response = await fetch(`/api/v1/checkout/${checkoutSessionId}/websocket-info/`)
      if (!response.ok) {
        throw new Error('Failed to get WebSocket connection info')
      }
      
      const connectionInfo = await response.json()
      
      // Connect to WebSocket
      const ws = new WebSocket(connectionInfo.websocket_url)
      websocketRef.current = ws

      ws.onopen = () => {
        setStatus('connected')
        setError(null)
        reconnectAttemptsRef.current = 0
        setLastMessage('Connected to payment status updates')
      }

      ws.onmessage = (event) => {
        const data: WebSocketMessage = JSON.parse(event.data)
        handleMessage(data)
      }

      ws.onclose = () => {
        setStatus('disconnected')
        setLastMessage('Connection closed')
        handleReconnect()
      }

      ws.onerror = (error) => {
        setStatus('error')
        setError('WebSocket connection error')
        setLastMessage('Connection error occurred')
      }

    } catch (error) {
      setStatus('error')
      setError(error instanceof Error ? error.message : 'Failed to connect')
      setLastMessage('Failed to establish connection')
    }
  }

  const handleMessage = (data: WebSocketMessage) => {
    setLastMessage(`Received: ${data.type}`)

    switch (data.type) {
      case 'initial_status':
        setCheckoutData({
          checkout_session_id: data.checkout_session_id!,
          status: data.status as any,
          action_type: 'upgrade', // This would come from the actual data
          amount: data.amount!,
          currency: data.currency!,
          expires_at: new Date().toISOString(), // This would come from the actual data
          created_at: new Date().toISOString(), // This would come from the actual data
        })
        updateProgress(data.status as any)
        break

      case 'status_update':
        if (checkoutData) {
          setCheckoutData(prev => prev ? { ...prev, status: data.status as any } : null)
        }
        updateProgress(data.status as any)
        break

      case 'checkout_completed':
        if (checkoutData) {
          setCheckoutData(prev => prev ? { ...prev, status: 'completed' } : null)
        }
        setProgress(100)
        setLastMessage('Payment completed successfully!')
        onComplete?.(data.subscription_id!)
        break

      case 'checkout_failed':
        if (checkoutData) {
          setCheckoutData(prev => prev ? { ...prev, status: 'failed' } : null)
        }
        setProgress(0)
        setError(data.error_message || 'Payment failed')
        setLastMessage('Payment failed')
        onError?.(data.error_message || 'Payment failed')
        break

      case 'pong':
        setLastMessage('Connection alive')
        break

      case 'error':
        setError(data.error_message || 'Unknown error')
        setLastMessage('Error occurred')
        break
    }
  }

  const updateProgress = (status: string) => {
    switch (status) {
      case 'pending':
        setProgress(25)
        break
      case 'processing':
        setProgress(75)
        break
      case 'completed':
        setProgress(100)
        break
      case 'failed':
        setProgress(0)
        break
      default:
        setProgress(0)
    }
  }

  const handleReconnect = () => {
    if (reconnectAttemptsRef.current < maxReconnectAttempts) {
      reconnectAttemptsRef.current++
      setTimeout(() => {
        setLastMessage(`Attempting to reconnect (${reconnectAttemptsRef.current}/${maxReconnectAttempts})`)
        connectWebSocket()
      }, 1000 * reconnectAttemptsRef.current)
    } else {
      setError('Failed to reconnect after multiple attempts')
      setLastMessage('Reconnection failed')
    }
  }

  const sendPing = () => {
    if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
      websocketRef.current.send(JSON.stringify({ type: 'ping' }))
    }
  }

  const disconnect = () => {
    if (websocketRef.current) {
      websocketRef.current.close()
    }
  }

  useEffect(() => {
    connectWebSocket()

    // Send ping every 30 seconds to keep connection alive
    const pingInterval = setInterval(sendPing, 30000)

    return () => {
      clearInterval(pingInterval)
      disconnect()
    }
  }, [checkoutSessionId])

  return (
    <Card className="w-full max-w-md mx-auto">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg">Payment Status</CardTitle>
          <div className="flex items-center gap-2">
            {status === 'connected' ? (
              <Wifi className="w-4 h-4 text-green-500" />
            ) : (
              <WifiOff className="w-4 h-4 text-red-500" />
            )}
            <Badge variant="outline" className="text-xs">
              {status}
            </Badge>
          </div>
        </div>
        <CardDescription>
          Real-time updates for checkout session: {checkoutSessionId}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {checkoutData && (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Status</span>
              <Badge className={getStatusColor(checkoutData.status)}>
                {getStatusIcon(checkoutData.status)}
                {checkoutData.status}
              </Badge>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Amount</span>
              <span className="text-sm">
                {checkoutData.amount} {checkoutData.currency}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Action</span>
              <span className="text-sm capitalize">{checkoutData.action_type}</span>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span>Progress</span>
                <span>{progress}%</span>
              </div>
              <Progress value={progress} className="w-full" />
            </div>
          </div>
        )}

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-md">
            <div className="flex items-center gap-2 text-red-800">
              <AlertCircle className="w-4 h-4" />
              <span className="text-sm font-medium">Error</span>
            </div>
            <p className="text-sm text-red-700 mt-1">{error}</p>
          </div>
        )}

        <div className="p-3 bg-gray-50 border border-gray-200 rounded-md">
          <p className="text-xs text-gray-600 font-medium">Last Activity</p>
          <p className="text-xs text-gray-500 mt-1">{lastMessage}</p>
        </div>
      </CardContent>

      <CardFooter className="flex gap-2">
        <Button
          variant="outline"
          size="sm"
          onClick={sendPing}
          disabled={status !== 'connected'}
        >
          Ping
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={connectWebSocket}
          disabled={status === 'connecting'}
        >
          Reconnect
        </Button>
        <Button
          variant="destructive"
          size="sm"
          onClick={disconnect}
          disabled={status === 'disconnected'}
        >
          Disconnect
        </Button>
      </CardFooter>
    </Card>
  )
}

export default CheckoutWebSocket
