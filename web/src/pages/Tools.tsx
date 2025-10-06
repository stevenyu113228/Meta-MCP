import { useEffect, useState } from 'react';
import { toolsAPI } from '../lib/api';
import { Search, Star, Wrench } from 'lucide-react';

export default function Tools() {
  const [tools, setTools] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [categories, setCategories] = useState<string[]>([]);

  useEffect(() => {
    loadCategories();
    handleSearch();
  }, []);

  const loadCategories = async () => {
    try {
      const response = await toolsAPI.getCategories();
      setCategories(response.data.categories || []);
    } catch (error) {
      console.error('Failed to load categories:', error);
    }
  };

  const handleSearch = async () => {
    try {
      setLoading(true);
      const response = await toolsAPI.search(
        searchQuery || '',
        20,
        selectedCategory || undefined
      );
      setTools(response.data.results || []);
    } catch (error) {
      console.error('Failed to search tools:', error);
      setTools([]);
    } finally {
      setLoading(false);
    }
  };

  const toggleFavorite = async (toolId: string, isFavorite: boolean) => {
    try {
      await toolsAPI.favorite(toolId, !isFavorite);
      // Update local state
      setTools(
        tools.map((tool) =>
          tool.id === toolId ? { ...tool, is_favorite: !isFavorite } : tool
        )
      );
    } catch (error) {
      console.error('Failed to toggle favorite:', error);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      handleSearch();
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery, selectedCategory]);

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Tools Browser</h1>
      <p className="text-gray-600 mb-8">Search and browse available MCP tools</p>

      {/* Search and Filters */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search tools by name or description..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="">All Categories</option>
            {categories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-gray-500">Searching...</div>
        </div>
      ) : tools.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Wrench className="w-16 h-16 mx-auto text-gray-400 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No tools found</h3>
          <p className="text-gray-600">Try adjusting your search query or filters</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {tools.map((tool) => (
            <div key={tool.id} className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-start">
                  <div className="p-2 bg-blue-100 text-blue-600 rounded-lg">
                    <Wrench className="w-5 h-5" />
                  </div>
                  <div className="ml-3">
                    <h3 className="text-lg font-semibold text-gray-900">{tool.name}</h3>
                    <p className="text-sm text-gray-500">{tool.mcp_server_name}</p>
                  </div>
                </div>
                <button
                  onClick={() => toggleFavorite(tool.id, tool.is_favorite)}
                  className={`p-2 rounded-lg transition-colors ${
                    tool.is_favorite
                      ? 'text-yellow-500 hover:bg-yellow-50'
                      : 'text-gray-400 hover:bg-gray-50'
                  }`}
                >
                  <Star className={`w-5 h-5 ${tool.is_favorite ? 'fill-current' : ''}`} />
                </button>
              </div>
              <p className="text-gray-700 mb-3 line-clamp-2">{tool.description}</p>
              <div className="flex flex-wrap gap-2">
                {tool.category && (
                  <span className="px-2 py-1 bg-blue-100 text-blue-700 text-xs font-medium rounded">
                    {tool.category}
                  </span>
                )}
                {tool.tags &&
                  tool.tags.slice(0, 3).map((tag: string) => (
                    <span
                      key={tag}
                      className="px-2 py-1 bg-gray-100 text-gray-700 text-xs font-medium rounded"
                    >
                      {tag}
                    </span>
                  ))}
              </div>
              {tool.usage_count > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-200 text-sm text-gray-500">
                  Used {tool.usage_count} times
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
