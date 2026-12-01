<!-- ============================================================================
  frontend/src/components/BodyScan/BodyMetricsForm.tsx — Manual Measurements Input
  ============================================================================ -->

import React, { useState } from 'react';
import { Save, AlertCircle, CheckCircle } from 'lucide-react';

interface BodyMetricsFormProps {
  onSave?: (metrics: any) => void;
  disabled?: boolean;
}

export const BodyMetricsForm: React.FC<BodyMetricsFormProps> = ({ onSave, disabled = false }) => {
  const [metrics, setMetrics] = useState({
    body_fat_pct: '',
    muscle_mass_kg: '',
    water_pct: '',
    shoulders_cm: '',
    chest_cm: '',
    waist_cm: '',
    hips_cm: '',
    thigh_cm: '',
    arm_cm: '',
    calf_cm: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setMetrics((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const payload = Object.fromEntries(
        Object.entries(metrics).filter(([, v]) => v !== '')
      );

      if (Object.keys(payload).length === 0) {
        setError('Please enter at least one measurement');
        setLoading(false);
        return;
      }

      const response = await fetch('/api/v1/body/metrics', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...payload,
          recorded_at: new Date().toISOString(),
          source: 'manual',
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to save metrics');
      }

      const data = await response.json();
      setSuccess(true);
      setMetrics({
        body_fat_pct: '',
        muscle_mass_kg: '',
        water_pct: '',
        shoulders_cm: '',
        chest_cm: '',
        waist_cm: '',
        hips_cm: '',
        thigh_cm: '',
        arm_cm: '',
        calf_cm: '',
      });
      onSave?.(data);

      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save metrics');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold mb-6">📏 Body Measurements</h2>

      <form onSubmit={handleSubmit}>
        {/* Body Composition */}
        <div className="mb-8">
          <h3 className="text-lg font-semibold mb-4">Body Composition</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">Body Fat %</label>
              <input
                type="number"
                name="body_fat_pct"
                value={metrics.body_fat_pct}
                onChange={handleChange}
                placeholder="e.g., 24.5"
                step="0.1"
                min="5"
                max="60"
                className="w-full border rounded-lg px-3 py-2"
                disabled={disabled}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Muscle Mass (kg)</label>
              <input
                type="number"
                name="muscle_mass_kg"
                value={metrics.muscle_mass_kg}
                onChange={handleChange}
                placeholder="e.g., 32.5"
                step="0.1"
                min="10"
                className="w-full border rounded-lg px-3 py-2"
                disabled={disabled}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Water %</label>
              <input
                type="number"
                name="water_pct"
                value={metrics.water_pct}
                onChange={handleChange}
                placeholder="e.g., 52"
                step="0.1"
                min="35"
                max="70"
                className="w-full border rounded-lg px-3 py-2"
                disabled={disabled}
              />
            </div>
          </div>
        </div>

        {/* Measurements */}
        <div className="mb-8">
          <h3 className="text-lg font-semibold mb-4">Measurements (cm)</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            {[
              { key: 'shoulders_cm', label: 'Shoulders' },
              { key: 'chest_cm', label: 'Chest' },
              { key: 'waist_cm', label: 'Waist' },
              { key: 'hips_cm', label: 'Hips' },
              { key: 'thigh_cm', label: 'Thigh' },
              { key: 'arm_cm', label: 'Arm' },
              { key: 'calf_cm', label: 'Calf' },
            ].map(({ key, label }) => (
              <div key={key}>
                <label className="block text-sm font-medium mb-2">{label}</label>
                <input
                  type="number"
                  name={key}
                  value={metrics[key as keyof typeof metrics]}
                  onChange={handleChange}
                  placeholder="cm"
                  step="0.1"
                  min="0"
                  className="w-full border rounded-lg px-2 py-2 text-sm"
                  disabled={disabled}
                />
              </div>
            ))}
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mb-6 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span className="text-sm text-red-700">{error}</span>
          </div>
        )}

        {/* Success */}
        {success && (
          <div className="mb-6 p-3 bg-green-50 border border-green-200 rounded-lg flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-500" />
            <span className="text-sm text-green-700">Measurements saved!</span>
          </div>
        )}

        {/* Submit */}
        <button
          type="submit"
          disabled={loading || disabled}
          className="w-full bg-green-500 hover:bg-green-600 disabled:bg-gray-400 text-white font-medium py-3 rounded-lg transition flex items-center justify-center gap-2"
        >
          <Save className="w-5 h-5" />
          {loading ? 'Saving...' : 'Save Measurements'}
        </button>
      </form>
    </div>
  );
};
