'use client'

import { useState, useEffect } from 'react'
import { api } from '@/lib/api-client'
import { Video, Play } from 'lucide-react'
import Link from 'next/link'

export default function VideoStudioPage() {
  const [brands, setBrands] = useState<any[]>([])
  const [prompt, setPrompt] = useState('')
  const [brand, setBrand] = useState('')
  const [market, setMarket] = useState('')
  const [imagePath, setImagePath] = useState('')
  const [generating, setGenerating] = useState(false)
  const [jobId, setJobId] = useState('')
  const [result, setResult] = useState<any>(null)

  useEffect(() => {
    fetchBrands()
  }, [])

  const fetchBrands = async () => {
    try {
      const res = await api.getBrands()
      setBrands(res.data.brands || [])
    } catch (error) {
      console.error('Error fetching brands:', error)
    }
  }

  const handleGenerate = async () => {
    if (!imagePath) {
      alert('Please provide an image path')
      return
    }

    setGenerating(true)
    setResult(null)

    try {
      const res = await api.generateVideo({
        image_path: imagePath,
        prompt: prompt || undefined,
        brand: brand || undefined,
      })
      setJobId(res.data.job_id)
      pollJobStatus(res.data.job_id)
    } catch (error: any) {
      alert(`Generation failed: ${error.response?.data?.detail || error.message}`)
      setGenerating(false)
    }
  }

  const pollJobStatus = async (id: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await api.getVideoJobStatus(id)
        if (res.data.status === 'complete') {
          setResult(res.data)
          setGenerating(false)
          clearInterval(interval)
        } else if (res.data.status === 'failed') {
          alert(`Video generation failed: ${res.data.error}`)
          setGenerating(false)
          clearInterval(interval)
        }
      } catch (error) {
        console.error('Error polling job status:', error)
      }
    }, 2000)
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <Link href="/" className="text-blue-400 hover:text-blue-300">← Back to Home</Link>
        </div>

        <h1 className="text-4xl font-bold mb-8 flex items-center">
          <Video className="mr-3" />
          Video Studio
        </h1>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-2xl font-semibold mb-4">Video Parameters</h2>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Brand</label>
                  <select
                    value={brand}
                    onChange={(e) => setBrand(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">Select a brand</option>
                    {brands.map((b: any, idx: number) => (
                      <option key={idx} value={b.brand}>{b.brand}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Market (optional)</label>
                  <input
                    type="text"
                    value={market}
                    onChange={(e) => setMarket(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                    placeholder="e.g., North America"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Source Image Path *</label>
                  <input
                    type="text"
                    value={imagePath}
                    onChange={(e) => setImagePath(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                    placeholder="e.g., /data/outputs/images/image.png"
                  />
                  <p className="text-xs text-gray-400 mt-1">
                    Tip: Generate an image first in Image Studio, then use its path here
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Prompt (optional)</label>
                  <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    rows={4}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                    placeholder="Describe the video motion/animation..."
                  />
                </div>
              </div>
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || !imagePath}
              className="w-full px-6 py-3 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 rounded font-semibold transition"
            >
              {generating ? 'Generating Video...' : 'Generate Video'}
            </button>

            {generating && jobId && (
              <div className="bg-blue-900 p-4 rounded">
                <p>Job ID: {jobId}</p>
                <p>Status: Processing... (this may take a while)</p>
              </div>
            )}
          </div>

          <div className="bg-gray-800 p-6 rounded-lg">
            <h2 className="text-2xl font-semibold mb-4">Result</h2>

            {result ? (
              <div className="space-y-4">
                <video
                  src={`http://localhost:8000${result.video_path}`}
                  controls
                  className="w-full rounded"
                />
                <div className="text-sm text-gray-400">
                  <p>Job ID: {result.job_id}</p>
                  <p>Status: {result.status}</p>
                </div>
                <a
                  href={`http://localhost:8000${result.video_path}`}
                  download
                  className="block w-full px-4 py-2 bg-green-600 hover:bg-green-700 rounded text-center font-semibold transition"
                >
                  Download Video
                </a>
              </div>
            ) : (
              <div className="text-center text-gray-400 py-12">
                <Play className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p>Generated video will appear here</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
