'use client'

import { useState, useEffect } from 'react'
import { api } from '@/lib/api-client'
import { Image as ImageIcon, Sparkles, Download } from 'lucide-react'
import Link from 'next/link'

export default function ImageStudioPage() {
  const [brands, setBrands] = useState<any[]>([])
  const [prompt, setPrompt] = useState('')
  const [brand, setBrand] = useState('')
  const [market, setMarket] = useState('')
  const [stylePreset, setStylePreset] = useState('')
  const [lightingPreset, setLightingPreset] = useState('')
  const [templateType, setTemplateType] = useState('')
  const [useOrchestrator, setUseOrchestrator] = useState(true)
  const [steps, setSteps] = useState(4)
  const [size, setSize] = useState('512x512')
  const [seed, setSeed] = useState(-1)
  const [generating, setGenerating] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [presets, setPresets] = useState<any>({ style_presets: [], lighting_presets: [] })
  const [templates, setTemplates] = useState<any[]>([])
  const [enhancedPrompt, setEnhancedPrompt] = useState('')
  const [negativePrompt, setNegativePrompt] = useState('')

  useEffect(() => {
    fetchBrands()
    fetchPresets()
    fetchTemplates()
  }, [])

  const fetchBrands = async () => {
    try {
      const res = await api.getBrands()
      setBrands(res.data.brands || [])
    } catch (error) {
      console.error('Error fetching brands:', error)
    }
  }

  const fetchPresets = async () => {
    try {
      const res = await api.getPresets()
      setPresets(res.data)
    } catch (error) {
      console.error('Error fetching presets:', error)
    }
  }

  const fetchTemplates = async () => {
    try {
      const res = await api.getTemplates('image')
      setTemplates(res.data.templates || [])
    } catch (error) {
      console.error('Error fetching templates:', error)
    }
  }

  const handlePreview = async () => {
    if (!brand || !prompt) {
      alert('Please select a brand and enter a prompt')
      return
    }

    try {
      const res = await api.previewPrompt({
        prompt,
        brand,
        market: market || undefined,
        template_type: templateType || undefined,
        style_preset: stylePreset || undefined,
        lighting_preset: lightingPreset || undefined,
      })
      setEnhancedPrompt(res.data.enhanced_prompt)
      setNegativePrompt(res.data.negative_prompt)
    } catch (error: any) {
      alert(`Preview failed: ${error.response?.data?.detail || error.message}`)
    }
  }

  const handleGenerate = async () => {
    if (!prompt) {
      alert('Please enter a prompt')
      return
    }

    setGenerating(true)
    setResult(null)

    try {
      const res = await api.generateImage({
        prompt,
        brand: brand || undefined,
        market: market || undefined,
        template_type: templateType || undefined,
        style_preset: stylePreset || undefined,
        lighting_preset: lightingPreset || undefined,
        use_orchestrator: useOrchestrator && !!brand,
        steps,
        size,
        seed,
      })
      setResult(res.data)
    } catch (error: any) {
      alert(`Generation failed: ${error.response?.data?.detail || error.message}`)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <Link href="/" className="text-blue-400 hover:text-blue-300">← Back to Home</Link>
        </div>

        <h1 className="text-4xl font-bold mb-8 flex items-center">
          <ImageIcon className="mr-3" />
          Image Studio
        </h1>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-2xl font-semibold mb-4">Prompt & Brand</h2>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Brand *</label>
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
                  <label className="block text-sm font-medium mb-2">Prompt *</label>
                  <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    rows={4}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                    placeholder="Describe the image you want to generate..."
                  />
                </div>

                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={useOrchestrator}
                    onChange={(e) => setUseOrchestrator(e.target.checked)}
                    className="w-4 h-4"
                  />
                  <label className="text-sm">Use Brand DNAi Enhancement</label>
                </div>
              </div>
            </div>

            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-2xl font-semibold mb-4">Style & Parameters</h2>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Template</label>
                  <select
                    value={templateType}
                    onChange={(e) => setTemplateType(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">None</option>
                    {templates.map((t: any, idx: number) => (
                      <option key={idx} value={t.id}>{t.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Style Preset</label>
                  <select
                    value={stylePreset}
                    onChange={(e) => setStylePreset(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">None</option>
                    {presets.style_presets.map((p: any, idx: number) => (
                      <option key={idx} value={p.id}>{p.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Lighting Preset</label>
                  <select
                    value={lightingPreset}
                    onChange={(e) => setLightingPreset(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">None</option>
                    {presets.lighting_presets.map((p: any, idx: number) => (
                      <option key={idx} value={p.id}>{p.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Size</label>
                  <select
                    value={size}
                    onChange={(e) => setSize(e.target.value)}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="512x512">512x512</option>
                    <option value="768x768">768x768</option>
                    <option value="1024x1024">1024x1024</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Steps: {steps}</label>
                  <input
                    type="range"
                    min="1"
                    max="20"
                    value={steps}
                    onChange={(e) => setSteps(parseInt(e.target.value))}
                    className="w-full"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Seed</label>
                  <input
                    type="number"
                    value={seed}
                    onChange={(e) => setSeed(parseInt(e.target.value))}
                    className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 focus:outline-none"
                    placeholder="-1 for random"
                  />
                </div>
              </div>
            </div>

            {(enhancedPrompt || negativePrompt) && (
              <div className="bg-gray-800 p-6 rounded-lg">
                <h2 className="text-2xl font-semibold mb-4">Enhanced Prompt Preview</h2>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">Enhanced Prompt</label>
                    <div className="p-4 bg-gray-700 rounded text-sm">{enhancedPrompt}</div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Negative Prompt</label>
                    <div className="p-4 bg-gray-700 rounded text-sm">{negativePrompt}</div>
                  </div>
                </div>
              </div>
            )}

            <div className="flex gap-4">
              <button
                onClick={handlePreview}
                disabled={!brand || !prompt}
                className="px-6 py-3 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 rounded font-semibold transition flex items-center"
              >
                <Sparkles className="mr-2 w-5 h-5" />
                Preview Enhanced Prompt
              </button>

              <button
                onClick={handleGenerate}
                disabled={generating || !prompt}
                className="px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 rounded font-semibold transition"
              >
                {generating ? 'Generating...' : 'Generate Image'}
              </button>
            </div>
          </div>

          <div className="bg-gray-800 p-6 rounded-lg">
            <h2 className="text-2xl font-semibold mb-4">Result</h2>

            {result ? (
              <div className="space-y-4">
                <img
                  src={`http://localhost:8000${result.image_path}`}
                  alt="Generated"
                  className="w-full rounded"
                />
                <div className="text-sm text-gray-400">
                  <p>Item ID: {result.item_id}</p>
                  {result.enhanced_prompt && (
                    <p className="mt-2">Enhanced: Yes</p>
                  )}
                </div>
                <a
                  href={`http://localhost:8000${result.image_path}`}
                  download
                  className="block w-full px-4 py-2 bg-green-600 hover:bg-green-700 rounded text-center font-semibold transition"
                >
                  <Download className="inline mr-2 w-4 h-4" />
                  Download
                </a>
              </div>
            ) : (
              <div className="text-center text-gray-400 py-12">
                <ImageIcon className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p>Generated image will appear here</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
