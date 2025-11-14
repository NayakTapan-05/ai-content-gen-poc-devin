'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api-client'
import { Image, Video, Database, Settings, MessageSquare } from 'lucide-react'

export default function HomePage() {
  const [stats, setStats] = useState({ brands: 0, media: 0 })

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [brandsRes, mediaRes] = await Promise.all([
          api.getBrands(),
          api.getMediaLibrary(100)
        ])
        setStats({
          brands: brandsRes.data.brands?.length || 0,
          media: mediaRes.data.items?.length || 0
        })
      } catch (error) {
        console.error('Error fetching stats:', error)
      }
    }
    fetchStats()
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-gray-900">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center mb-16">
          <h1 className="text-6xl font-bold text-white mb-4">
            Brand DNAi Content Studio
          </h1>
          <p className="text-xl text-gray-300 mb-8">
            Generate brand-true images and videos powered by your brand knowledge
          </p>
          <div className="flex gap-4 justify-center">
            <Link
              href="/image"
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition"
            >
              Generate Image
            </Link>
            <Link
              href="/video"
              className="px-6 py-3 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-semibold transition"
            >
              Generate Video
            </Link>
            <Link
              href="/brand-dnai"
              className="px-6 py-3 bg-green-600 hover:bg-green-700 text-white rounded-lg font-semibold transition"
            >
              Upload Brand DNAi
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-16">
          <Link href="/image" className="bg-gray-800 p-6 rounded-lg hover:bg-gray-700 transition">
            <Image className="w-12 h-12 text-blue-500 mb-4" />
            <h3 className="text-xl font-semibold text-white mb-2">Image Studio</h3>
            <p className="text-gray-400">Generate brand-aware images</p>
          </Link>

          <Link href="/video" className="bg-gray-800 p-6 rounded-lg hover:bg-gray-700 transition">
            <Video className="w-12 h-12 text-purple-500 mb-4" />
            <h3 className="text-xl font-semibold text-white mb-2">Video Studio</h3>
            <p className="text-gray-400">Create brand-consistent videos</p>
          </Link>

          <Link href="/brand-dnai" className="bg-gray-800 p-6 rounded-lg hover:bg-gray-700 transition">
            <Database className="w-12 h-12 text-green-500 mb-4" />
            <h3 className="text-xl font-semibold text-white mb-2">Brand DNAi</h3>
            <p className="text-gray-400">Upload brand knowledge</p>
          </Link>

          <Link href="/library" className="bg-gray-800 p-6 rounded-lg hover:bg-gray-700 transition">
            <MessageSquare className="w-12 h-12 text-yellow-500 mb-4" />
            <h3 className="text-xl font-semibold text-white mb-2">Library</h3>
            <p className="text-gray-400">View generated content</p>
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-gray-800 p-8 rounded-lg">
            <h3 className="text-3xl font-bold text-white mb-2">{stats.brands}</h3>
            <p className="text-gray-400">Brands Ingested</p>
          </div>
          <div className="bg-gray-800 p-8 rounded-lg">
            <h3 className="text-3xl font-bold text-white mb-2">{stats.media}</h3>
            <p className="text-gray-400">Assets Generated</p>
          </div>
        </div>

        <div className="mt-8 flex gap-4 justify-center">
          <Link href="/settings" className="text-gray-400 hover:text-white transition">
            <Settings className="inline mr-2" />
            Settings
          </Link>
        </div>
      </div>
    </div>
  )
}
