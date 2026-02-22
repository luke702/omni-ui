/**
 * WebSocket Service for Real-time Execution Updates
 * Provides real-time progress notifications for executions and batch runs
 */

import { io } from 'socket.io-client'

class WebSocketService {
  constructor() {
    this.socket = null
    this.connected = false
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.reconnectDelay = 1000
    this.listeners = new Map()
    this.subscriptions = {
      executions: new Set(),
      batches: new Set(),
      imports: new Set()
    }
  }

  /**
   * Connect to WebSocket server
   * @param {string} url - WebSocket URL (defaults to current host)
   */
  connect(url = null) {
    if (this.socket && this.socket.connected) {
      return
    }

    const wsUrl = url || this._getWebSocketUrl()
    
    try {
      this._connectSocketIO(wsUrl)
    } catch (error) {
      console.error('[WS] Connection error:', error)
      this._scheduleReconnect()
    }
  }

  /**
   * Get WebSocket URL based on current location
   */
  _getWebSocketUrl() {
    // In development, use localhost:5001 (backend server)
    // In production, use current host
    const isDev = import.meta.env.DEV
    if (isDev) {
      return 'http://localhost:5001'
    }
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:'
    const host = window.location.host
    return `${protocol}//${host}`
  }

  /**
   * Connect using Socket.IO client
   */
  _connectSocketIO(url) {
    this.socket = io(url, {
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: this.reconnectDelay
    })

    this._setupSocketIOEvents()
  }

  /**
   * Setup Socket.IO event handlers
   */
  _setupSocketIOEvents() {
    this.socket.on('connect', () => {
      console.log('[WS] Connected:', this.socket.id)
      this.connected = true
      this.reconnectAttempts = 0
      this._resubscribeAll()
      this._emit('connected', { connected: true })
    })

    this.socket.on('disconnect', (reason) => {
      console.log('[WS] Disconnected:', reason)
      this.connected = false
      this._emit('disconnected', { reason })
    })

    this.socket.on('connect_error', (error) => {
      console.error('[WS] Connection error:', error)
      this._emit('error', { error })
    })

    // Execution updates
    this.socket.on('execution_update', (data) => {
      this._emit('execution_update', data)
    })

    this.socket.on('step_update', (data) => {
      this._emit('step_update', data)
    })

    // Batch run updates
    this.socket.on('batch_update', (data) => {
      this._emit('batch_update', data)
    })

    this.socket.on('batch_item_update', (data) => {
      this._emit('batch_item_update', data)
    })

    this.socket.on('batch_list_update', (data) => {
      this._emit('batch_list_update', data)
    })

    // Import task updates
    this.socket.on('import_update', (data) => {
      this._emit('import_update', data)
    })
  }

  /**
   * Schedule reconnection attempt
   */
  _scheduleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.log('[WS] Max reconnect attempts reached')
      return
    }

    this.reconnectAttempts++
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)
    console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`)
    
    setTimeout(() => {
      this.connect()
    }, delay)
  }

  /**
   * Resubscribe to all previous subscriptions after reconnect
   */
  _resubscribeAll() {
    // Resubscribe to executions
    this.subscriptions.executions.forEach(id => {
      this._sendSubscribe('subscribe_execution', id)
    })

    // Resubscribe to batches
    this.subscriptions.batches.forEach(id => {
      this._sendSubscribe('subscribe_batch', id)
    })

    // Resubscribe to imports
    this.subscriptions.imports.forEach(id => {
      this._sendSubscribe('subscribe_import', id)
    })
  }

  /**
   * Send subscription message
   */
  _sendSubscribe(event, id) {
    if (this.socket && this.connected) {
      if (this.socket.emit) {
        this.socket.emit(event, { [event.includes('execution') ? 'execution_id' : event.includes('batch') ? 'batch_id' : 'task_id']: id })
      } else {
        this.socket.send(JSON.stringify({ event, data: { id } }))
      }
    }
  }

  /**
   * Subscribe to execution updates
   * @param {string} executionId - Execution ID to subscribe to
   */
  subscribeExecution(executionId) {
    this.subscriptions.executions.add(executionId)
    this._sendSubscribe('subscribe_execution', executionId)
  }

  /**
   * Unsubscribe from execution updates
   * @param {string} executionId - Execution ID to unsubscribe from
   */
  unsubscribeExecution(executionId) {
    this.subscriptions.executions.delete(executionId)
    if (this.socket && this.connected && this.socket.emit) {
      this.socket.emit('unsubscribe_execution', { execution_id: executionId })
    }
  }

  /**
   * Subscribe to batch run updates
   * @param {string} batchId - Batch ID to subscribe to
   */
  subscribeBatch(batchId) {
    this.subscriptions.batches.add(batchId)
    this._sendSubscribe('subscribe_batch', batchId)
  }

  /**
   * Unsubscribe from batch run updates
   * @param {string} batchId - Batch ID to unsubscribe from
   */
  unsubscribeBatch(batchId) {
    this.subscriptions.batches.delete(batchId)
    if (this.socket && this.connected && this.socket.emit) {
      this.socket.emit('unsubscribe_batch', { batch_id: batchId })
    }
  }

  /**
   * Subscribe to import task updates
   * @param {string} taskId - Import task ID to subscribe to
   */
  subscribeImport(taskId) {
    this.subscriptions.imports.add(taskId)
    this._sendSubscribe('subscribe_import', taskId)
  }

  /**
   * Unsubscribe from import task updates
   * @param {string} taskId - Import task ID to unsubscribe from
   */
  unsubscribeImport(taskId) {
    this.subscriptions.imports.delete(taskId)
    if (this.socket && this.connected && this.socket.emit) {
      this.socket.emit('unsubscribe_import', { task_id: taskId })
    }
  }

  /**
   * Register event listener
   * @param {string} event - Event name
   * @param {function} callback - Callback function
   * @returns {function} Unsubscribe function
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set())
    }
    this.listeners.get(event).add(callback)
    
    // Return unsubscribe function
    return () => {
      const callbacks = this.listeners.get(event)
      if (callbacks) {
        callbacks.delete(callback)
      }
    }
  }

  /**
   * Remove event listener
   * @param {string} event - Event name
   * @param {function} callback - Callback function
   */
  off(event, callback) {
    const callbacks = this.listeners.get(event)
    if (callbacks) {
      callbacks.delete(callback)
    }
  }

  /**
   * Emit event to all listeners
   * @param {string} event - Event name
   * @param {any} data - Event data
   */
  _emit(event, data) {
    const callbacks = this.listeners.get(event)
    if (callbacks) {
      callbacks.forEach(callback => {
        try {
          callback(data)
        } catch (error) {
          console.error(`[WS] Callback error for ${event}:`, error)
        }
      })
    }
  }

  /**
   * Disconnect from WebSocket server
   */
  disconnect() {
    if (this.socket) {
      if (this.socket.disconnect) {
        this.socket.disconnect()
      } else if (this.socket.close) {
        this.socket.close()
      }
      this.socket = null
      this.connected = false
    }
    this.subscriptions.executions.clear()
    this.subscriptions.batches.clear()
    this.subscriptions.imports.clear()
  }

  /**
   * Check if connected
   * @returns {boolean}
   */
  isConnected() {
    return this.connected
  }
}

// Create singleton instance
const wsService = new WebSocketService()

// Export composable for Vue components
export function useWebSocket() {
  return {
    connect: (url) => wsService.connect(url),
    disconnect: () => wsService.disconnect(),
    isConnected: () => wsService.isConnected(),
    on: (event, callback) => wsService.on(event, callback),
    off: (event, callback) => wsService.off(event, callback),
    subscribeExecution: (id) => wsService.subscribeExecution(id),
    unsubscribeExecution: (id) => wsService.unsubscribeExecution(id),
    subscribeBatch: (id) => wsService.subscribeBatch(id),
    unsubscribeBatch: (id) => wsService.unsubscribeBatch(id),
    subscribeImport: (id) => wsService.subscribeImport(id),
    unsubscribeImport: (id) => wsService.unsubscribeImport(id)
  }
}

// Export singleton for direct use
export default wsService
