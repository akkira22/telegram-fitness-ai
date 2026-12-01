<!-- ============================================================================
  frontend/src/components/BodyScan/ProgressChart.tsx — Before/After Visualization
  ============================================================================ -->

import React, { useState, useEffect } from 'react';
import { TrendingDown, TrendingUp, Calendar } from 'lucide-react';

interface ProgressChartProps {
  userId?: string;
  disabled?: boolean;
}

export const ProgressChart: React.FC<ProgressChartProps> = ({ disabled = false }) => {
  const [progress, setProgress] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const handleLoadProgress = async () => {
    if (!startDate || !endDate) return;

    setLoading(true);
    try {
      const response = await fetch(
        `/api/v1/body/progress?start_date=${startDate}&end_date=${endDate}`,
        {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        }
      );

      if (response.ok) {
        const data = await response.json();
        setProgress(data);
      }
    } catch (err) {
      console.error('Failed to load progress:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold mb-6">📈 Progress Tracker</h2>

      {/* Date Range Selection */}
      <div className="mb-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-sm font-medium mb-2">Start Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full border rounded-lg px-3 py-2"
            disabled={disabled}
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">End Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="w-full border rounded-lg px-3 py-2"
            disabled={disabled}
          />
        </div>
        <div className="flex items-end">
          <button
            onClick={handleLoadProgress}
            disabled={loading || disabled || !startDate || !endDate}
            className="w-full bg-blue-500 hover:bg-blue-600 disabled:bg-gray-400 text-white font-medium py-2 rounded-lg transition"
          >
            {loading ? 'Loading...' : 'View Progress'}
          </button>
        </div>
      </div>

      {progress && (
        <div className="space-y-6">
          {/* Overall Assessment */}
          <div className="bg-gradient-to-r from-blue-50 to-blue-100 p-6 rounded-lg">
            <div className="text-center">
              <div className="text-4xl font-bold text-blue-600 mb-2">
                {progress.overall_progress?.toUpperCase()}
              </div>
              <p className="text-gray-700">Overall Progress Assessment</p>
            </div>
          </div>

          {/* Changes Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Body Fat Change */}
            {progress.body_fat_change_pct !== null && (
              <div className="p-4 bg-gradient-to-br from-orange-50 to-orange-100 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium">Body Fat</span>
                  {progress.body_fat_change_pct < 0 ? (
                    <TrendingDown className="w-5 h-5 text-green-600" />
                  ) : (
                    <TrendingUp className="w-5 h-5 text-red-600" />
                  )}
                </div>
                <div className={`text-3xl font-bold ${
                  progress.body_fat_change_pct < 0 ? 'text-green-600' : 'text-red-600'
                }`}>
                  {progress.body_fat_change_pct > 0 ? '+' : ''}{progress.body_fat_change_pct.toFixed(1)}%
                </div>
              </div>
            )}

            {/* Muscle Mass Change */}
            {progress.muscle_mass_change_kg !== null && (
              <div className="p-4 bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium">Muscle Mass</span>
                  {progress.muscle_mass_change_kg > 0 ? (
                    <TrendingUp className="w-5 h-5 text-green-600" />
                  ) : (
                    <TrendingDown className="w-5 h-5 text-red-600" />
                  )}
                </div>
                <div className={`text-3xl font-bold ${
                  progress.muscle_mass_change_kg > 0 ? 'text-green-600' : 'text-red-600'
                }`}>
                  {progress.muscle_mass_change_kg > 0 ? '+' : ''}{progress.muscle_mass_change_kg.toFixed(1)} kg
                </div>
              </div>
            )}
          </div>

          {/* Measurements Changes */}
          {Object.keys(progress.measurements_change || {}).length > 0 && (
            <div>
              <h3 className="font-semibold mb-4">Measurement Changes</h3>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {Object.entries(progress.measurements_change).map(([key, value]: [string, any]) => (
                  <div key={key} className="p-3 bg-gray-50 rounded-lg text-center">
                    <div className="text-sm font-medium text-gray-600 mb-1">
                      {key.replace('_', ' ').toUpperCase()}
                    </div>
                    <div className={`text-lg font-bold ${
                      value < 0 ? 'text-green-600' : 'text-orange-600'
                    }`}>
                      {value > 0 ? '+' : ''}{value.toFixed(1)} cm
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Recommendations */}
          {progress.recommendations && progress.recommendations.length > 0 && (
            <div className="bg-blue-50 p-4 rounded-lg">
              <h3 className="font-semibold mb-3">💡 AI Recommendations</h3>
              <ul className="space-y-2">
                {progress.recommendations.map((rec: string, idx: number) => (
                  <li key={idx} className="text-sm text-gray-700 flex gap-2">
                    <span>•</span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
