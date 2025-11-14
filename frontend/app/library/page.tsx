'use client'

import { useState, useEffect } from 'react'
import { api } from '@/lib/api-client'
import { Image, Video, Download, Eye } from 'lucide-react'
import Link from 'next/link'

export default function LibraryPage() {
  const [items, setItems] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    fetchLibrary()
  }, [])

  const fetchLibrary = async () => {
    setLoading(true)
    try {
      const res = await api.getMediaLibrary(100)
      setItems(res.data.items || [])
    } catch (error) {
      console.error('Error fetching library:', error)
    } finally {
      setLoading(false)
    }
  }

  const filteredItems = items.filter(item => {
    if (filter === 'all') return true
    if (filter === 'image') return item.mime_type?.includes('image')
    if (filter === 'video') return item.mime_type?.includes('video')
    return true
  })

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <Link href="/" className="text-blue-400 hover:text-blue-300">← Back to Home</Link>
        </div>

        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold">Library & History</h1>

          <div className="flex gap-2">
            <button
              onClick={() => setFilter('all')}
              className={`px-4 py-2 rounded ${filter === 'all' ? 'bg-blue-600' : 'bg-gray-700'}`}
            >
              All
            </button>
            <button
              onClick={() => setFilter('image')}
              className={`px-4 py-2 rounded ${filter === 'image' ? 'bg-blue-600' : 'bg-gray-700'}`}
            >
              Images
            </button>
            <button
              onClick={() => setFilter('video')}
              className={`px-4 py-2 rounded ${filter === 'video' ? 'bg-blue-600' : 'bg-gray-700'}`}
            >
              Videos
            </button>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <p className="text-gray-400">Loading library...</p>
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-400">No items in library yet. Generate some content to get started!</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredItems.map((item: any) => (
              <div key={item.id} className="bg-gray-800 rounded-lg overflow-hidden">
                <div className="aspect-video bg-gray-700 flex items-center justify-center">
                  {item.mime_type?.includes('image') ? (
                    item.file_path ? (
                      <img
                        src={`http://localhost:8000${item.file_path}`}
                        alt={item.prompt}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Image className="w-16 h-16 text-gray-500" />
                    )
                  ) : item.mime_type?.includes('video') ? (
                    item.file_path ? (
                      <video
                        src={`http://localhost:8000${item.file_path}`}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Video className="w-16 h-16 text-gray-500" />
                    )
                  ) : (
                    <div className="text-gray-500">Unknown type</div>
                  )}
                </div>

                <div className="p-4">
                  <div className="flex items-center gap-2 mb-2">
                    {item.mime_type?.includes('image') ? (
                      <Image className="w-4 h-4 text-blue-400" />
                    ) : (
                      <Video className="w-4 h-4 text-purple-400" />
                    )}
                    <span className="text-sm font-semibold">{item.model || 'Unknown'}</span>
                  </div>

                  <p className="text-sm text-gray-400 mb-2 line-clamp-2">
                    {item.prompt || 'No prompt'}
                  </p>

                  <div className="text-xs text-gray-500 mb-3">
                    {item.timestamp ? new Date(item.timestamp).toLocaleDateString() : 'Unknown date'}
                  </div>

                  <div className="flex gap-2">
                    {item.file_path && (
                      <a
                        href={`http://localhost:8000${item.file_path}`}
                        download
                        className="flex-1 px-3 py-2 bg-green-600 hover:bg-green-700 rounded text-sm text-center transition"
                      >
                        <Download className="inline w-4 h-4 mr-1" />
                        Download
                      </a>
                    )}
                    <button
                      onClick={async () => {
                        try {
                          const res = await api.getMediaItem(item.id)
                          alert(JSON.stringify(res.data, null, 2))
                        } catch (error) {
                          alert('Failed to fetch item details')
                        }
                      }}
                      className="px-3 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm transition"
                    >
                      <Eye className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
