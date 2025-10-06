import { useEffect, useState } from 'react';
import { mcpServersAPI } from '../lib/api';
import { Server, Play, Square, Trash2, Plus, RefreshCw } from 'lucide-react';

export default function MCPServers() {
  const [servers, setServers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);

  useEffect(() => {
    loadServers();
  }, []);

  const loadServers = async () => {
    try {
      setLoading(true);
      const response = await mcpServersAPI.list();
      // API returns array directly, not wrapped in { servers: [...] }
      setServers(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      console.error('Failed to load servers:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleStart = async (id: string) => {
    try {
      await mcpServersAPI.start(id);
      await loadServers();
    } catch (error) {
      console.error('Failed to start server:', error);
    }
  };

  const handleStop = async (id: string) => {
    try {
      await mcpServersAPI.stop(id);
      await loadServers();
    } catch (error) {
      console.error('Failed to stop server:', error);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this server?')) return;
    try {
      await mcpServersAPI.delete(id);
      await loadServers();
    } catch (error) {
      console.error('Failed to delete server:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading...</div>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">MCP Servers</h1>
          <p className="text-gray-600 mt-1">Manage your MCP server connections</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          <Plus className="w-5 h-5 mr-2" />
          Add Server
        </button>
      </div>

      {servers.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Server className="w-16 h-16 mx-auto text-gray-400 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No servers configured</h3>
          <p className="text-gray-600 mb-4">Get started by adding your first MCP server</p>
          <button
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            <Plus className="w-5 h-5 mr-2" />
            Add Server
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6">
          {servers.map((server) => (
            <div key={server.id} className="bg-white rounded-lg shadow p-6">
              <div className="flex items-start justify-between">
                <div className="flex items-start">
                  <div
                    className={`p-3 rounded-lg ${
                      server.status === 'running'
                        ? 'bg-green-100 text-green-600'
                        : server.status === 'stopped'
                        ? 'bg-gray-100 text-gray-600'
                        : 'bg-red-100 text-red-600'
                    }`}
                  >
                    <Server className="w-6 h-6" />
                  </div>
                  <div className="ml-4">
                    <h3 className="text-lg font-semibold text-gray-900">{server.name}</h3>
                    <p className="text-sm text-gray-600 mt-1">
                      Command: <code className="bg-gray-100 px-2 py-1 rounded">{server.command}</code>
                    </p>
                    {server.args && server.args.length > 0 && (
                      <p className="text-sm text-gray-600 mt-1">
                        Args: <code className="bg-gray-100 px-2 py-1 rounded">{server.args.join(' ')}</code>
                      </p>
                    )}
                    <div className="flex items-center mt-2">
                      <span
                        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          server.status === 'running'
                            ? 'bg-green-100 text-green-800'
                            : server.status === 'stopped'
                            ? 'bg-gray-100 text-gray-800'
                            : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {server.status}
                      </span>
                      {server.tool_count !== undefined && (
                        <span className="ml-3 text-sm text-gray-500">
                          {server.tool_count} tools
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex space-x-2">
                  {server.status === 'running' ? (
                    <button
                      onClick={() => handleStop(server.id)}
                      className="p-2 text-gray-600 hover:bg-gray-100 rounded-lg"
                      title="Stop server"
                    >
                      <Square className="w-5 h-5" />
                    </button>
                  ) : (
                    <button
                      onClick={() => handleStart(server.id)}
                      className="p-2 text-green-600 hover:bg-green-50 rounded-lg"
                      title="Start server"
                    >
                      <Play className="w-5 h-5" />
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(server.id)}
                    className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                    title="Delete server"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showAddModal && <AddServerModal onClose={() => setShowAddModal(false)} onSuccess={loadServers} />}
    </div>
  );
}

function AddServerModal({ onClose, onSuccess }: { onClose: () => void; onSuccess: () => void }) {
  const [formData, setFormData] = useState({
    name: '',
    command: '',
    args: '',
    env: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSaving(true);
      setError('');

      const args = formData.args.split(' ').filter(Boolean);
      const env = formData.env ? JSON.parse(formData.env) : {};

      await mcpServersAPI.create({
        name: formData.name,
        command: formData.command,
        args,
        env,
      });

      onSuccess();
      onClose();
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to create server');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-md w-full p-6">
        <h2 className="text-xl font-bold text-gray-900 mb-4">Add MCP Server</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Server Name
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Command
            </label>
            <input
              type="text"
              value={formData.command}
              onChange={(e) => setFormData({ ...formData, command: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="npx"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Arguments (space-separated)
            </label>
            <input
              type="text"
              value={formData.args}
              onChange={(e) => setFormData({ ...formData, args: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="-y @modelcontextprotocol/server-filesystem /tmp"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Environment (JSON)
            </label>
            <textarea
              value={formData.env}
              onChange={(e) => setFormData({ ...formData, env: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder='{"API_KEY": "value"}'
              rows={3}
            />
          </div>
          {error && <div className="text-sm text-red-600">{error}</div>}
          <div className="flex space-x-3 pt-4">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              {saving ? 'Creating...' : 'Create Server'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
            >
              Cancel
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
