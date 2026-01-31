'use client'

import { useState } from 'react'
import { Search, FileText, Clock, TrendingUp } from 'lucide-react'
import axios from 'axios'

interface SearchResult {
  rank: number
  content: string
  source: string
  source_type: string
  metadata: Record<string, any>
}

interface SearchResponse {
  query: string
  results: SearchResult[]
  count: number
  response_time_ms: number
}

export default function Home() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState<SearchResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError(null)

    try {
      const response = await axios.post<SearchResponse>(
        'http://localhost:8000/search',
        {
          query: query,
          k: 10,
        }
      )
      setResults(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            Semantic Search
          </h1>
          <p className="text-xl text-gray-600">
            AI-powered knowledge retrieval with production-grade architecture
          </p>
        </div>

        {/* Search Bar */}
        <form onSubmit={handleSearch} className="max-w-3xl mx-auto mb-12">
          <div className="relative">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search your knowledge base..."
              className="w-full px-6 py-4 text-lg border-2 border-gray-300 rounded-full focus:outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-200 shadow-lg"
            />
            <button
              type="submit"
              disabled={loading}
              className="absolute right-2 top-2 bg-primary-600 text-white px-6 py-2 rounded-full hover:bg-primary-700 disabled:opacity-50 transition-colors flex items-center gap-2"
            >
              <Search className="w-5 h-5" />
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
        </form>

        {/* Error Message */}
        {error && (
          <div className="max-w-3xl mx-auto mb-8 p-4 bg-red-100 border border-red-400 text-red-700 rounded-lg">
            {error}
          </div>
        )}

        {/* Results */}
        {results && (
          <div className="max-w-4xl mx-auto">
            {/* Stats */}
            <div className="grid grid-cols-3 gap-4 mb-8">
              <div className="bg-white p-4 rounded-lg shadow-md">
                <div className="flex items-center gap-2 text-gray-600 mb-2">
                  <FileText className="w-5 h-5" />
                  <span className="text-sm">Results</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {results.count}
                </div>
              </div>
              <div className="bg-white p-4 rounded-lg shadow-md">
                <div className="flex items-center gap-2 text-gray-600 mb-2">
                  <Clock className="w-5 h-5" />
                  <span className="text-sm">Response Time</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {results.response_time_ms}ms
                </div>
              </div>
              <div className="bg-white p-4 rounded-lg shadow-md">
                <div className="flex items-center gap-2 text-gray-600 mb-2">
                  <TrendingUp className="w-5 h-5" />
                  <span className="text-sm">Query</span>
                </div>
                <div className="text-sm font-semibold text-gray-900 truncate">
                  {results.query}
                </div>
              </div>
            </div>

            {/* Results List */}
            <div className="space-y-4">
              {results.results.map((result) => (
                <div
                  key={result.rank}
                  className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow"
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <span className="bg-primary-100 text-primary-700 px-3 py-1 rounded-full text-sm font-semibold">
                        #{result.rank}
                      </span>
                      <span className="text-sm text-gray-500 capitalize">
                        {result.source_type}
                      </span>
                    </div>
                    <span className="text-xs text-gray-400 truncate max-w-xs">
                      {result.source}
                    </span>
                  </div>
                  <p className="text-gray-700 leading-relaxed">
                    {result.content}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty State */}
        {!results && !loading && (
          <div className="max-w-2xl mx-auto text-center text-gray-500">
            <Search className="w-16 h-16 mx-auto mb-4 opacity-50" />
            <p className="text-lg">
              Enter a query above to search your knowledge base
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

