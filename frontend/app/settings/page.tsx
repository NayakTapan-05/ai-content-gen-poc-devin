'use client'

import { useState } from 'react'
import { api } from '@/lib/api-client'
import { Settings as SettingsIcon, Trash2, Database, Image, Video } from 'lucide-react'
import Link from 'next/link'

export default function SettingsPage() {
  const [clearing, setClearing] = useState(false)
  const [message, setMessage] = useState('')

  const handleClearVectorStore = async () => {
    if (!confirm('Are you sure you want to clear all brand knowledge? This cannot be undone.')) {
      return
    }

    setClearing(true)
    setMessage('')

    try {
      const res = await api.clearVectorStore()
      setMessage(res.data.message || 'Vector store cleared successfully')
    } catch (error: any) {
      setMessage(`Failed: ${error.response?.data?.detail || error.message}`)
    } finally {
      setClearing(false)
    }
  }

  const handleClearOutputs = async () => {
    if (!confirm('Are you sure you want to delete all generated images and videos? This cannot be undone.')) {
      return
    }

    setClearing(true)
    setMessage('')

    try {
      const res = await api.clearOutputs()
      setMessage(res.data.message || 'Outputs cleared successfully')
    } catch (error: any) {
      setMessage(`Failed: ${error.response?.data?.detail || error.message}`)
    } finally {
      setClearing(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <Link href="/" className="text-blue-400 hover:text-blue-300">← Back to Home</Link>
        </div>

        <h1 className="text-4xl font-bold mb-8 flex items-center">
          <SettingsIcon className="mr-3" />
          Settings
        </h1>

        <div className="max-w-3xl space-y-6">
          <div className="bg-gray-800 p-6 rounded-lg">
            <h2 className="text-2xl font-semibold mb-4">Engine Information</h2>
            <div className="space-y-3 text-gray-300">
              <div className="flex items-center gap-3">
                <Image className="w-5 h-5 text-blue-400" />
                <div>
                  <p className="font-semibold">Image Generation</p>
                  <p className="text-sm text-gray-400">HuggingFace Inference API (Free)</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Video className="w-5 h-5 text-purple-400" />
                <div>
                  <p className="font-semibold">Video Generation</p>
                  <p className="text-sm text-gray-400">Frame Composition (Local)</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Database className="w-5 h-5 text-green-400" />
                <div>
                  <p className="font-semibold">Embeddings</p>
                  <p className="text-sm text-gray-400">sentence-transformers/all-MiniLM-L6-v2 (Local)</p>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-gray-800 p-6 rounded-lg">
            <h2 className="text-2xl font-semibold mb-4">Maintenance</h2>
            <div className="space-y-4">
              <div className="flex items-start justify-between p-4 bg-gray-700 rounded">
                <div className="flex-1">
                  <h3 className="font-semibold mb-1">Clear Vector Store</h3>
                  <p className="text-sm text-gray-400">
                    Remove all brand knowledge from the vector database. You will need to re-ingest documents.
                  </p>
                </div>
                <button
                  onClick={handleClearVectorStore}
                  disabled={clearing}
                  className="ml-4 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 rounded font-semibold transition flex items-center"
                >
                  <Trash2 className="w-4 h-4 mr-2" />
                  Clear
                </button>
              </div>

              <div className="flex items-start justify-between p-4 bg-gray-700 rounded">
                <div className="flex-1">
                  <h3 className="font-semibold mb-1">Clear Generated Outputs</h3>
                  <p className="text-sm text-gray-400">
                    Delete all generated images and videos from the outputs directory.
                  </p>
                </div>
                <button
                  onClick={handleClearOutputs}
                  disabled={clearing}
                  className="ml-4 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 rounded font-semibold transition flex items-center"
                >
                  <Trash2 className="w-4 h-4 mr-2" />
                  Clear
                </button>
              </div>
            </div>
          </div>

          {message && (
            <div className={`p-4 rounded ${message.includes('Failed') ? 'bg-red-900' : 'bg-green-900'}`}>
              {message}
            </div>
          )}

          <div className="bg-gray-800 p-6 rounded-lg">
            <h2 className="text-2xl font-semibold mb-4">About</h2>
            <div className="text-gray-300 space-y-2">
              <p><strong>Version:</strong> 1.0.0</p>
              <p><strong>Backend:</strong> FastAPI</p>
              <p><strong>Frontend:</strong> Next.js + React + TypeScript</p>
              <p><strong>Database:</strong> SQLite + ChromaDB</p>
              <p className="text-sm text-gray-400 mt-4">
                Brand DNAi Content Studio - A local-first, free-only AI content generation platform.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
