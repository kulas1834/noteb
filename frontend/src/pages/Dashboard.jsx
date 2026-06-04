import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Upload, FileText, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  useEffect(() => {
    fetchFiles();
  }, []);

  const fetchFiles = async () => {
    try {
      const response = await axios.get(`${API}/files`);
      setFiles(response.data);
    } catch (error) {
      console.error('Dosyalar yüklenirken hata:', error);
      toast.error('Dosyalar yüklenemedi');
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf') && !file.name.toLowerCase().endsWith('.pptx')) {
      toast.error('Sadece PDF veya PPTX dosyaları yükleyebilirsiniz');
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Dosya başarıyla yüklendi!');
      fetchFiles();
    } catch (error) {
      console.error('Yükleme hatası:', error);
      toast.error(error.response?.data?.detail || 'Dosya yüklenemedi');
    } finally {
      setUploading(false);
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileInputChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileUpload(e.target.files[0]);
    }
  };

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="border-b border-[#E4E4E7] bg-white">
        <div className="max-w-7xl mx-auto px-6 py-6">
          <h1 className="text-4xl sm:text-5xl font-black tracking-tight text-[#002FA7]" style={{ fontFamily: 'Outfit, sans-serif' }}>
            NoteB
          </h1>
          <p className="mt-2 text-base text-[#52525B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
            Ders notlarınızı sesli anlatan ve sınav soruları oluşturan akıllı asistanınız
          </p>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-12">
        {/* Upload Area */}
        <div
          data-testid="file-upload-area"
          className={`file-upload-area rounded-lg p-12 text-center mb-12 ${
            dragActive ? 'bg-[#F4F4F5] border-[#002FA7]' : 'bg-white'
          }`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
        >
          <input
            type="file"
            id="file-input"
            data-testid="file-input"
            className="hidden"
            accept=".pdf,.pptx"
            onChange={handleFileInputChange}
            disabled={uploading}
          />
          <label htmlFor="file-input" className="cursor-pointer">
            <div className="flex flex-col items-center">
              {uploading ? (
                <Loader2 className="w-16 h-16 text-[#002FA7] animate-spin mb-4" />
              ) : (
                <Upload className="w-16 h-16 text-[#002FA7] mb-4" />
              )}
              <h3 className="text-xl font-semibold text-[#09090B] mb-2" style={{ fontFamily: 'Outfit, sans-serif' }}>
                {uploading ? 'Yükleniyor...' : 'Dosya Yükle'}
              </h3>
              <p className="text-[#52525B] text-base">
                PDF veya PPTX dosyanızı buraya sürükleyin ya da tıklayarak seçin
              </p>
            </div>
          </label>
        </div>

        {/* Files List */}
        <div>
          <h2 className="text-2xl font-bold text-[#09090B] mb-6" style={{ fontFamily: 'Outfit, sans-serif' }}>
            Yüklenen Dosyalar
          </h2>
          
          {files.length === 0 ? (
            <div className="text-center py-12">
              <img
                src="https://images.pexels.com/photos/8947698/pexels-photo-8947698.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"
                alt="Dosya yok"
                className="w-64 h-64 mx-auto object-cover rounded-lg mb-4 opacity-50"
              />
              <p className="text-[#52525B] text-lg">Henüz dosya yüklenmemiş</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {files.map((file) => (
                <Card
                  key={file.id}
                  data-testid={`file-card-${file.id}`}
                  className="border border-[#E4E4E7] hover:border-[#002FA7] transition-all duration-200 cursor-pointer"
                  onClick={() => navigate(`/file/${file.id}`)}
                >
                  <CardContent className="p-6">
                    <div className="flex items-start mb-4">
                      <FileText className="w-8 h-8 text-[#002FA7] mr-3" />
                      <div className="flex-1">
                        <h3 className="font-semibold text-[#09090B] text-lg mb-1" style={{ fontFamily: 'Outfit, sans-serif' }}>
                          {file.filename}
                        </h3>
                        <p className="text-sm text-[#52525B]">
                          {file.file_type.toUpperCase()} • {new Date(file.upload_date).toLocaleDateString('tr-TR')}
                        </p>
                      </div>
                    </div>
                    <div className="flex gap-2 mt-4">
                      {file.has_audio && (
                        <span className="px-2 py-1 bg-[#22C55E] text-white text-xs rounded-md" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                          Sesli
                        </span>
                      )}
                      {file.has_quiz && (
                        <span className="px-2 py-1 bg-[#FFCC00] text-[#09090B] text-xs rounded-md" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                          Sorular
                        </span>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Dashboard;