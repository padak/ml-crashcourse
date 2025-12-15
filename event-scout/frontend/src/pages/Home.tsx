import { useQuery } from '@tanstack/react-query';
import { fetchHealth } from '../api/client';

export default function Home() {
  const { data: health, isLoading, error } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <div className="max-w-4xl w-full">
        <div className="bg-white rounded-lg shadow-xl p-8 md:p-12">
          <div className="text-center mb-8">
            <h1 className="text-5xl font-bold text-gray-900 mb-4">
              Event Scout
            </h1>
            <p className="text-xl text-gray-600 mb-8">
              B2B Conference Research Tool
            </p>

            {/* Health Status Indicator */}
            <div className="inline-flex items-center gap-3 px-6 py-3 rounded-full bg-gray-50 border border-gray-200">
              <span className="text-sm font-medium text-gray-700">
                Backend Status:
              </span>
              {isLoading && (
                <span className="flex items-center gap-2 text-sm text-gray-500">
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse"></div>
                  Checking...
                </span>
              )}
              {error && (
                <span className="flex items-center gap-2 text-sm text-red-600">
                  <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                  Offline
                </span>
              )}
              {health && (
                <span className="flex items-center gap-2 text-sm text-green-600">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  {health.status}{health.version && ` (v${health.version})`}
                </span>
              )}
            </div>
          </div>

          <div className="mt-12 text-center">
            <p className="text-gray-500 text-sm">
              Search functionality coming soon...
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
