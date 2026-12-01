# ============================================================================
# frontend/src/components/FoodInput.jsx — Advanced Food Input UI
# ============================================================================
"""React components for barcode, OCR, voice, restaurant input."""

import React, { useState, useRef } from 'react';
import './FoodInput.css';

export function BarcodeScanner() {
  const [barcode, setBarcode] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleScan = async () => {
    if (!barcode.trim() || barcode.length < 8) {
      setError('Invalid barcode format (8-13 digits required)');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/v1/food/barcode', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          barcode: barcode.trim(),
          barcode_type: barcode.length === 13 ? 'ean13' : 'upc',
          country: 'US'
        })
      });

      if (!response.ok) throw new Error('Barcode lookup failed');

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err.message || 'Lookup failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="barcode-scanner">
      <h3>📱 Scan Barcode</h3>
      
      <div className="input-group">
        <input
          type="text"
          placeholder="Enter EAN/UPC barcode"
          value={barcode}
          onChange={(e) => setBarcode(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleScan()}
          disabled={loading}
        />
        <button onClick={handleScan} disabled={loading}>
          {loading ? 'Looking up...' : 'Scan'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {result && result.found && (
        <div className="result">
          <div className="food-info">
            <h4>{result.name}</h4>
            {result.brand && <p>Brand: {result.brand}</p>}
            <p>Confidence: {Math.round(result.confidence * 100)}%</p>
            
            {result.nutrients && result.nutrients.length > 0 && (
              <div className="nutrients">
                <h5>Nutrition (per 100g)</h5>
                {result.nutrients.slice(0, 4).map((nut) => (
                  <div key={nut.nutrient_code} className="nutrient">
                    <span>{nut.nutrient_code}</span>
                    <strong>{nut.amount_per_100g}</strong>
                    <span>{nut.unit}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {result && !result.found && (
        <div className="warning">
          ❌ Barcode not found in database. Try OCR or voice input.
        </div>
      )}
    </div>
  );
}


export function ImageOCR() {
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const fileInputRef = useRef(null);

  const handleImageSelect = (file) => {
    if (!file.type.startsWith('image/')) {
      setError('Please select an image file');
      return;
    }

    setImage(file);
    setError('');

    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target.result);
    reader.readAsDataURL(file);
  };

  const handleOCR = async () => {
    if (!image) {
      setError('Please select an image');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('image_file', image);

      const response = await fetch('/api/v1/food/ocr', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: formData
      });

      if (!response.ok) throw new Error('Image recognition failed');

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err.message || 'OCR failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="image-ocr">
      <h3>📷 Food Image Recognition</h3>

      <div className="image-upload">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={(e) => handleImageSelect(e.target.files[0])}
          disabled={loading}
          style={{ display: 'none' }}
        />
        <button onClick={() => fileInputRef.current?.click()} disabled={loading}>
          Choose Image
        </button>
      </div>

      {preview && (
        <div className="image-preview">
          <img src={preview} alt="Food preview" />
          <button onClick={handleOCR} disabled={loading}>
            {loading ? 'Analyzing...' : 'Recognize Food'}
          </button>
        </div>
      )}

      {error && <div className="error">{error}</div>}

      {result && result.success && (
        <div className="result">
          <div className="food-info">
            <h4>{result.name}</h4>
            {result.brand && <p>Brand: {result.brand}</p>}
            <p>Confidence: {Math.round(result.confidence * 100)}%</p>

            {result.detected_items && result.detected_items.length > 0 && (
              <div className="items">
                <h5>Detected Items</h5>
                <ul>
                  {result.detected_items.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            )}

            {result.warnings && result.warnings.length > 0 && (
              <div className="warnings">
                {result.warnings.map((w, idx) => (
                  <p key={idx}>⚠️ {w}</p>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {result && !result.success && (
        <div className="warning">
          ❌ Could not recognize food. Try a clearer image.
        </div>
      )}
    </div>
  );
}


export function VoiceRecipeInput() {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleParse = async () => {
    if (!text.trim()) {
      setError('Please describe the food');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/v1/food/voice', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          text: text.trim()
        })
      });

      if (!response.ok) throw new Error('Recipe parsing failed');

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err.message || 'Parsing failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="voice-recipe">
      <h3>🎤 Describe Your Meal</h3>

      <div className="examples">
        <p>Examples:</p>
        <ul>
          <li>"2 cups pasta with tomato sauce"</li>
          <li>"grilled chicken breast with rice"</li>
          <li>"1 slice pizza and a coke"</li>
        </ul>
      </div>

      <div className="input-group">
        <textarea
          placeholder="Describe the food you ate..."
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={loading}
          rows="4"
        />
        <button onClick={handleParse} disabled={loading}>
          {loading ? 'Parsing...' : 'Parse Recipe'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {result && result.success && result.items && result.items.length > 0 && (
        <div className="result">
          <h4>✅ Parsed Items</h4>
          <div className="items-list">
            {result.items.map((item, idx) => (
              <div key={idx} className="item">
                <strong>{item.food_name}</strong>
                <span>{item.portion_value} {item.portion_unit}</span>
                <small>Confidence: {Math.round(item.confidence * 100)}%</small>
              </div>
            ))}
          </div>
        </div>
      )}

      {result && !result.success && (
        <div className="warning">
          ❌ Could not parse recipe. Try being more specific.
        </div>
      )}
    </div>
  );
}


export function RestaurantSearch() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState([]);
  const [error, setError] = useState('');

  const handleSearch = async () => {
    if (!query.trim()) {
      setError('Please enter a search query');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/v1/food/restaurant', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          query: query.trim()
        })
      });

      if (!response.ok) throw new Error('Search failed');

      const data = await response.json();
      setResults(data.restaurants || []);
    } catch (err) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="restaurant-search">
      <h3>🍽️ Find Restaurants</h3>

      <div className="input-group">
        <input
          type="text"
          placeholder="Search restaurants (e.g., 'Pizza', 'Sushi')"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
          disabled={loading}
        />
        <button onClick={handleSearch} disabled={loading}>
          {loading ? 'Searching...' : 'Search'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {results.length > 0 && (
        <div className="results-list">
          {results.map((restaurant, idx) => (
            <div key={idx} className="restaurant">
              <h4>{restaurant.name}</h4>
              <p>{restaurant.cuisine}</p>
              {restaurant.distance_km && (
                <p className="distance">{restaurant.distance_km.toFixed(1)} km away</p>
              )}
              
              {restaurant.menu_items && restaurant.menu_items.length > 0 && (
                <div className="menu">
                  <h5>Menu Items</h5>
                  <ul>
                    {restaurant.menu_items.slice(0, 5).map((item, iIdx) => (
                      <li key={iIdx}>
                        {item.name}
                        {item.calories && <span>({item.calories} cal)</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {results.length === 0 && query && !error && !loading && (
        <div className="warning">
          No restaurants found for "{query}"
        </div>
      )}
    </div>
  );
}


export default function FoodInputPanel() {
  const [activeTab, setActiveTab] = useState('barcode');

  return (
    <div className="food-input-panel">
      <div className="tabs">
        <button
          className={`tab ${activeTab === 'barcode' ? 'active' : ''}`}
          onClick={() => setActiveTab('barcode')}
        >
          📱 Barcode
        </button>
        <button
          className={`tab ${activeTab === 'ocr' ? 'active' : ''}`}
          onClick={() => setActiveTab('ocr')}
        >
          📷 Photo
        </button>
        <button
          className={`tab ${activeTab === 'voice' ? 'active' : ''}`}
          onClick={() => setActiveTab('voice')}
        >
          🎤 Voice
        </button>
        <button
          className={`tab ${activeTab === 'restaurant' ? 'active' : ''}`}
          onClick={() => setActiveTab('restaurant')}
        >
          🍽️ Restaurant
        </button>
      </div>

      <div className="tab-content">
        {activeTab === 'barcode' && <BarcodeScanner />}
        {activeTab === 'ocr' && <ImageOCR />}
        {activeTab === 'voice' && <VoiceRecipeInput />}
        {activeTab === 'restaurant' && <RestaurantSearch />}
      </div>
    </div>
  );
}
