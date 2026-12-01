<!-- ============================================================================
  frontend/src/components/BodyScan/BodyScanUpload.tsx — Body Scan Photo Upload
  ============================================================================ -->

import React, { useState, useRef } from 'react';
import { Upload, Camera, AlertCircle, CheckCircle, Loader } from 'lucide-react';

interface BodyScanUploadProps {
  onScanComplete?: (scanType: string, analysis: any) => void;
  disabled?: boolean;
}

export const BodyScanUpload: React.FC<BodyScanUploadProps> = ({ onScanComplete, disabled = false }) => {
  const [scanType, setScanType] = useState<'front' | 'side' | 'back' | 'full'>('front');
  const [photo, setPhoto] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const scanTypes = [
    { value: 'front', label: '📸 Front View', hint: 'Face visible, full body' },
    { value: 'side', label: '➡️ Side View', hint: 'Right side profile' },
    { value: 'back', label: '🔙 Back View', hint: 'Full back view' },
    { value: 'full', label: '🔄 Full Body', hint: '360° analysis' },
  ] as const;

  const handlePhotoSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        setError('Photo must be less than 10MB');
        return;
      }
      setPhoto(file);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!photo) {
      setError('Please select a photo');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('photo', photo);
      formData.append('scan_type', scanType);

      const response = await fetch('/api/v1/body/scan', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Upload failed');
      }

      const data = await response.json();
      setSuccess(true);
      setPhoto(null);
      onScanComplete?.(scanType, data);

      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold mb-6">📸 Body Scan</h2>

      {/* Scan Type Selection */}
      <div className="mb-6">
        <label className="block text-sm font-medium mb-3">Select Scan Type</label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {scanTypes.map((type) => (
            <button
              key={type.value}
              onClick={() => setScanType(type.value)}
              className={`p-3 rounded-lg border-2 transition ${
                scanType === type.value
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 hover:border-gray-300'
              }`}
              disabled={disabled || loading}
            >
              <div className="font-medium text-sm">{type.label}</div>
              <div className="text-xs text-gray-600">{type.hint}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Photo Upload */}
      <div className="mb-6">
        <label className="block text-sm font-medium mb-3">Upload Photo</label>
        <div
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center cursor-pointer hover:border-blue-400 transition"
        >
          {photo ? (
            <div>
              <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-2" />
              <p className="font-medium">{photo.name}</p>
              <p className="text-sm text-gray-600">{(photo.size / 1024 / 1024).toFixed(2)}MB</p>
            </div>
          ) : (
            <div>
              <Upload className="w-12 h-12 text-gray-400 mx-auto mb-2" />
              <p className="font-medium">Click to upload photo</p>
              <p className="text-sm text-gray-600">or drag and drop</p>
              <p className="text-xs text-gray-500 mt-2">JPG, PNG up to 10MB</p>
            </div>
          )}
        </div>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handlePhotoSelect}
          className="hidden"
        />
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-6 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-500" />
          <span className="text-sm text-red-700">{error}</span>
        </div>
      )}

      {/* Success Message */}
      {success && (
        <div className="mb-6 p-3 bg-green-50 border border-green-200 rounded-lg flex items-center gap-2">
          <CheckCircle className="w-5 h-5 text-green-500" />
          <span className="text-sm text-green-700">Scan uploaded successfully!</span>
        </div>
      )}

      {/* Upload Button */}
      <button
        onClick={handleUpload}
        disabled={!photo || loading || disabled}
        className="w-full bg-blue-500 hover:bg-blue-600 disabled:bg-gray-400 text-white font-medium py-3 rounded-lg transition flex items-center justify-center gap-2"
      >
        {loading ? (
          <>
            <Loader className="w-5 h-5 animate-spin" />
            Analyzing...
          </>
        ) : (
          <>
            <Camera className="w-5 h-5" />
            Analyze Body Composition
          </>
        )}
      </button>

      {/* Tips */}
      <div className="mt-6 bg-blue-50 p-4 rounded-lg">
        <h3 className="font-medium text-sm mb-2">💡 Tips for Best Results:</h3>
        <ul className="text-sm text-gray-700 space-y-1">
          <li>✓ Good natural lighting</li>
          <li>✓ Minimal clothing (swimwear recommended)</li>
          <li>✓ Straight posture</li>
          <li>✓ Camera at chest level</li>
          <li>✓ Full body visible in frame</li>
        </ul>
      </div>
    </div>
  );
};
