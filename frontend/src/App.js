import React, { useState, useEffect } from 'react';
import '@/App.css';
import axios from 'axios';
import { Toaster, toast } from 'sonner';
import { Upload, Loader2, Camera, History } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [recentPredictions, setRecentPredictions] = useState([]);
  const [isDragging, setIsDragging] = useState(false);

  // Fetch recent predictions on mount
  useEffect(() => {
    fetchRecentPredictions();
  }, []);

  const fetchRecentPredictions = async () => {
    try {
      const response = await axios.get(`${API}/predictions/recent`);
      setRecentPredictions(response.data);
    } catch (error) {
      console.error('Error fetching recent predictions:', error);
    }
  };

  const handleFileSelect = (file) => {
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      toast.error('Please select a valid image file');
      return;
    }

    // Validate file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
      toast.error('Image size must be less than 10MB');
      return;
    }

    setSelectedFile(file);
    setPrediction(null);

    // Create preview
    const reader = new FileReader();
    reader.onloadend = () => {
      setPreview(reader.result);
    };
    reader.readAsDataURL(file);
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    handleFileSelect(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    handleFileSelect(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleSubmit = async () => {
    if (!selectedFile) {
      toast.error('Please select an image first');
      return;
    }

    setLoading(true);
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await axios.post(`${API}/predict`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setPrediction(response.data);
      toast.success('Breed identified successfully!');
      
      // Refresh recent predictions
      fetchRecentPredictions();
    } catch (error) {
      console.error('Prediction error:', error);
      toast.error(error.response?.data?.detail || 'Error identifying breed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const resetUpload = () => {
    setSelectedFile(null);
    setPreview(null);
    setPrediction(null);
  };

  return (
    <div className="min-h-screen">
      <Toaster position="top-center" richColors />
      
      {/* Header */}
      <header className="header-glass border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="icon-wrapper">
                <Camera className="w-7 h-7 text-ocean-600" />
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">Breed<span className="text-ocean-600">Sense</span></h1>
            </div>
            <div className="text-sm text-gray-600 hidden sm:block">
              AI-Powered Cattle Identification
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-12">
        <div className="grid lg:grid-cols-3 gap-6 lg:gap-8">
          {/* Left Column - Upload & Results */}
          <div className="lg:col-span-2 space-y-6">
            {/* Upload Card */}
            <Card className="glass-card p-6 sm:p-8">
              <h2 className="text-xl sm:text-2xl font-semibold text-gray-900 mb-6">Upload Cattle Image</h2>
              
              {!preview ? (
                <div
                  data-testid="upload-dropzone"
                  onDrop={handleDrop}
                  onDragOver={handleDragOver}
                  onDragLeave={handleDragLeave}
                  className={`upload-zone ${
                    isDragging ? 'border-ocean-500 bg-ocean-50/50' : 'border-gray-200'
                  }`}
                >
                  <Upload className="w-12 h-12 text-gray-400 mb-4" />
                  <p className="text-base sm:text-lg font-medium text-gray-700 mb-2">
                    Drag & drop your image here
                  </p>
                  <p className="text-sm text-gray-500 mb-4">or</p>
                  <label htmlFor="file-upload">
                    <Button data-testid="choose-file-button" className="btn-primary" type="button"
                      onClick={() => document.getElementById('file-upload').click()}
                    >
                      Choose File
                    </Button>
                  </label>
                  <input
                    id="file-upload"
                    data-testid="file-input"
                    type="file"
                    accept="image/*"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                  <p className="text-xs text-gray-500 mt-4">Supports: JPG, PNG, JPEG (Max 10MB)</p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="relative rounded-lg overflow-hidden bg-gray-50">
                    <img
                      data-testid="image-preview"
                      src={preview}
                      alt="Preview"
                      className="w-full h-auto max-h-96 object-contain"
                    />
                  </div>
                  <div className="flex flex-col sm:flex-row gap-3">
                    <Button
                      data-testid="identify-button"
                      onClick={handleSubmit}
                      disabled={loading}
                      className="btn-primary flex-1"
                    >
                      {loading ? (
                        <>
                          <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                          Identifying...
                        </>
                      ) : (
                        'Identify Breed'
                      )}
                    </Button>
                    <Button
                      data-testid="reset-button"
                      onClick={resetUpload}
                      disabled={loading}
                      variant="outline"
                      className="btn-secondary"
                    >
                      Upload New
                    </Button>
                  </div>
                </div>
              )}
            </Card>

            {/* Result Card */}
            {prediction && (
              <Card data-testid="prediction-result" className="glass-card p-6 sm:p-8 result-card">
                <h3 className="text-xl sm:text-2xl font-semibold text-gray-900 mb-4">Identification Result</h3>
                <div className="space-y-4">
                  <div className="result-item-center">
                    <span className="result-label-center">Identified Breed:</span>
                    <span data-testid="breed-name" className="result-value-large text-ocean-600">{prediction.breed_name}</span>
                  </div>
                  <div className="result-timestamp">
                    <span className="text-sm text-gray-500">
                      Identified on {new Date(prediction.timestamp).toLocaleDateString('en-US', {
                        month: 'long',
                        day: 'numeric',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </span>
                  </div>
                </div>
              </Card>
            )}
          </div>

          {/* Right Column - Recent Predictions */}
          <div className="lg:col-span-1">
            <Card className="glass-card p-6 sticky top-6">
              <div className="flex items-center space-x-2 mb-6">
                <History className="w-5 h-5 text-ocean-600" />
                <h3 className="text-lg sm:text-xl font-semibold text-gray-900">Recent Predictions</h3>
              </div>
              
              <div data-testid="recent-predictions-list" className="space-y-3 max-h-[600px] overflow-y-auto custom-scrollbar">
                {recentPredictions.length === 0 ? (
                  <p className="text-sm text-gray-500 text-center py-8">No predictions yet</p>
                ) : (
                  recentPredictions.map((pred) => (
                    <div
                      key={pred.id}
                      data-testid={`prediction-item-${pred.id}`}
                      className="prediction-item"
                    >
                      <div className="mb-1">
                        <span className="font-medium text-gray-900 text-sm">{pred.breed_name}</span>
                      </div>
                      <p className="text-xs text-gray-500">
                        {new Date(pred.timestamp).toLocaleDateString('en-US', {
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </Card>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="footer-glass border-t border-white/10 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="text-center text-sm text-gray-600">
            <p>© 2025 BreedSense. Powered by AI Technology.</p>
            <p className="mt-1 text-xs text-gray-500">Cattle breed identification made simple and accurate</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;