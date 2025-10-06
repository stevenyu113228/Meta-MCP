import { useEffect, useState } from 'react';
import { dashboardAPI, mcpServersAPI, toolsAPI } from '../lib/api';
import { Server, Wrench, Star, Activity } from 'lucide-react';

interface Stats {
  total_servers: number;
  active_servers: number;
  total_tools: number;
  favorite_tools: number;
  total_executions: number;
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [servers, setServers] = useState<any[]>([]);
  const [recentTools, setRecentTools] = useState<any[]>([]);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [statsRes, serversRes] = await Promise.all([
        dashboardAPI.stats(),
        mcpServersAPI.list(),
      ]);
      setStats(statsRes.data);
      setServers(Array.isArray(serversRes.data) ? serversRes.data : []);
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setLoading(false);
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
      <h1 className="text-3xl font-bold text-gray-900 mb-8">Dashboard</h1>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <StatCard
          icon={Server}
          title="MCP Servers"
          value={stats?.total_servers || 0}
          subtitle={`${stats?.active_servers || 0} active`}
          color="blue"
        />
        <StatCard
          icon={Wrench}
          title="Total Tools"
          value={stats?.total_tools || 0}
          subtitle="Available tools"
          color="green"
        />
        <StatCard
          icon={Star}
          title="Favorites"
          value={stats?.favorite_tools || 0}
          subtitle="Favorite tools"
          color="yellow"
        />
        <StatCard
          icon={Activity}
          title="Executions"
          value={stats?.total_executions || 0}
          subtitle="Total executions"
          color="purple"
        />
      </div>

      {/* MCP Servers Status */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">
          MCP Servers Status
        </h2>
        {servers.length === 0 ? (
          <p className="text-gray-500">No MCP servers configured</p>
        ) : (
          <div className="space-y-3">
            {servers.map((server) => (
              <div
                key={server.id}
                className="flex items-center justify-between p-4 bg-gray-50 rounded-lg"
              >
                <div className="flex items-center">
                  <div
                    className={`w-3 h-3 rounded-full mr-3 ${
                      server.status === 'running'
                        ? 'bg-green-500'
                        : server.status === 'stopped'
                        ? 'bg-gray-400'
                        : 'bg-red-500'
                    }`}
                  />
                  <div>
                    <h3 className="font-medium text-gray-900">{server.name}</h3>
                    <p className="text-sm text-gray-500">
                      {server.tool_count || 0} tools
                    </p>
                  </div>
                </div>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-medium ${
                    server.status === 'running'
                      ? 'bg-green-100 text-green-700'
                      : server.status === 'stopped'
                      ? 'bg-gray-100 text-gray-700'
                      : 'bg-red-100 text-red-700'
                  }`}
                >
                  {server.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

interface StatCardProps {
  icon: React.ElementType;
  title: string;
  value: number;
  subtitle: string;
  color: 'blue' | 'green' | 'yellow' | 'purple';
}

function StatCard({ icon: Icon, title, value, subtitle, color }: StatCardProps) {
  const colorClasses = {
    blue: 'bg-blue-100 text-blue-600',
    green: 'bg-green-100 text-green-600',
    yellow: 'bg-yellow-100 text-yellow-600',
    purple: 'bg-purple-100 text-purple-600',
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center">
        <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
          <Icon className="w-6 h-6" />
        </div>
        <div className="ml-4">
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-2xl font-bold text-gray-900">{value}</p>
          <p className="text-xs text-gray-500">{subtitle}</p>
        </div>
      </div>
    </div>
  );
}
