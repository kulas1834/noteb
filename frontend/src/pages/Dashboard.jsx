import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Upload, FileText, Loader2, FolderPlus, Folder, X, LogOut, User, BarChart3, Flame } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CATEGORY_COLORS = [
  '#002FA7', '#FFCC00', '#22C55E', '#EF4444',
  '#A855F7', '#F97316', '#06B6D4', '#EC4899'
];

const Dashboard = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [files, setFiles] = useState([]);
  const [categories, setCategories] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFilter, setSelectedFilter] = useState('all');
  const [newCategoryName, setNewCategoryName] = useState('');
  const [newCategoryColor, setNewCategoryColor] = useState(CATEGORY_COLORS[0]);
  const [categoryDialogOpen, setCategoryDialogOpen] = useState(false);
  const [uploadCategoryId, setUploadCategoryId] = useState('none');
  const [draggedFileId, setDraggedFileId] = useState(null);
  const [dragOverCategory, setDragOverCategory] = useState(null);
  const [streak, setStreak] = useState(null);

  useEffect(() => {
    fetchFiles();
    fetchCategories();
    fetchStreak();
  }, []);

  const fetchStreak = async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStreak(response.data.streak);
    } catch (error) {
      // ignore
    }
  };

  const fetchFiles = async () => {
    try {
      const response = await axios.get(`${API}/files`);
      setFiles(response.data);
    } catch (error) {
      console.error('Dosyalar yüklenirken hata:', error);
      toast.error('Dosyalar yüklenemedi');
    }
  };

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API}/categories`);
      setCategories(response.data);
    } catch (error) {
      console.error('Kategoriler yüklenirken hata:', error);
    }
  };

  const handleCreateCategory = async () => {
    if (!newCategoryName.trim()) {
      toast.error('Kategori adı boş olamaz');
      return;
    }
    try {
      await axios.post(`${API}/categories`, {
        name: newCategoryName.trim(),
        color: newCategoryColor
      });
      toast.success('Kategori oluşturuldu!');
      setNewCategoryName('');
      setNewCategoryColor(CATEGORY_COLORS[0]);
      setCategoryDialogOpen(false);
      fetchCategories();
    } catch (error) {
      toast.error('Kategori oluşturulamadı');
    }
  };

  const handleDeleteCategory = async (categoryId, e) => {
    e.stopPropagation();
    if (!window.confirm('Bu kategoriyi silmek istediğinizden emin misiniz?')) return;
    try {
      await axios.delete(`${API}/categories/${categoryId}`);
      toast.success('Kategori silindi');
      if (selectedFilter === categoryId) setSelectedFilter('all');
      fetchCategories();
      fetchFiles();
    } catch (error) {
      toast.error('Kategori silinemedi');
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
      const categoryParam = uploadCategoryId !== 'none' ? `?category_id=${uploadCategoryId}` : '';
      await axios.post(`${API}/upload${categoryParam}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Dosya başarıyla yüklendi!');
      fetchFiles();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Dosya yüklenemedi');
    } finally {
      setUploading(false);
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') setDragActive(true);
    else if (e.type === 'dragleave') setDragActive(false);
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
    if (e.target.files && e.target.files[0]) handleFileUpload(e.target.files[0]);
  };

  // Drag-and-drop file to category
  const handleFileDragStart = (e, fileId) => {
    setDraggedFileId(fileId);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleFileDragEnd = () => {
    setDraggedFileId(null);
    setDragOverCategory(null);
  };

  const handleCategoryDragOver = (e, categoryId) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    setDragOverCategory(categoryId);
  };

  const handleCategoryDragLeave = () => {
    setDragOverCategory(null);
  };

  const handleCategoryDrop = async (e, categoryId) => {
    e.preventDefault();
    setDragOverCategory(null);
    if (!draggedFileId) return;
    
    const targetCategory = categoryId === 'uncategorized' ? null : categoryId;
    try {
      const url = targetCategory
        ? `${API}/files/${draggedFileId}/category?category_id=${targetCategory}`
        : `${API}/files/${draggedFileId}/category`;
      await axios.patch(url);
      const categoryName = categoryId === 'uncategorized' 
        ? 'Kategorisiz' 
        : categories.find(c => c.id === categoryId)?.name || 'kategori';
      toast.success(`Dosya "${categoryName}" kategorisine taşındı`);
      fetchFiles();
    } catch (error) {
      toast.error('Dosya taşınamadı');
    } finally {
      setDraggedFileId(null);
    }
  };

  const filteredFiles = files.filter(file => {
    if (selectedFilter === 'all') return true;
    if (selectedFilter === 'uncategorized') return !file.category_id;
    return file.category_id === selectedFilter;
  });

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="border-b border-[#E4E4E7] bg-white sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-[#002FA7]" style={{ fontFamily: 'Outfit, sans-serif' }}>
              NoteB
            </h1>
            <p className="text-sm text-[#52525B] mt-1" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
              Ders notlarınızı sesli anlatan ve sınav soruları oluşturan akıllı asistanınız
            </p>
          </div>
          <div className="flex items-center gap-3">
            {streak && streak.current_streak > 0 && (
              <button
                data-testid="header-streak-badge"
                onClick={() => navigate('/stats')}
                className={`flex items-center gap-2 px-3 py-2 rounded-md transition-all ${
                  streak.status === 'active'
                    ? 'bg-gradient-to-r from-[#F97316] to-[#EF4444] text-white hover:scale-105'
                    : 'bg-[#FFCC00] text-[#09090B] hover:scale-105'
                }`}
              >
                <Flame className="w-4 h-4" strokeWidth={2.5} />
                <span className="font-bold text-sm">{streak.current_streak} Gün</span>
              </button>
            )}
            <Button
              data-testid="stats-button"
              variant="outline"
              onClick={() => navigate('/stats')}
              className="border-[#002FA7] text-[#002FA7] hover:bg-[#002FA7] hover:text-white"
            >
              <BarChart3 className="w-4 h-4 mr-2" />
              İstatistikler
            </Button>
            <div className="flex items-center gap-2 px-3 py-2 bg-[#F4F4F5] rounded-md" data-testid="user-info">
              <User className="w-4 h-4 text-[#52525B]" />
              <span className="text-sm text-[#09090B] font-medium">{user?.name}</span>
            </div>
            <Button
              data-testid="logout-button"
              variant="outline"
              onClick={logout}
              className="border-[#E4E4E7]"
            >
              <LogOut className="w-4 h-4 mr-2" />
              Çıkış
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Upload Area */}
        <div className="mb-10">
          {categories.length > 0 && (
            <div className="mb-4 flex items-center gap-3">
              <label className="text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                Yükleme Kategorisi:
              </label>
              <Select value={uploadCategoryId} onValueChange={setUploadCategoryId}>
                <SelectTrigger className="w-64" data-testid="upload-category-select">
                  <SelectValue placeholder="Kategori seçin" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">Kategorisiz</SelectItem>
                  {categories.map(cat => (
                    <SelectItem key={cat.id} value={cat.id}>
                      <span className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full" style={{ backgroundColor: cat.color }} />
                        {cat.name}
                      </span>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}
          
          <div
            data-testid="file-upload-area"
            className={`file-upload-area rounded-lg p-10 text-center ${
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
                  <Loader2 className="w-14 h-14 text-[#002FA7] animate-spin mb-3" />
                ) : (
                  <Upload className="w-14 h-14 text-[#002FA7] mb-3" />
                )}
                <h3 className="text-xl font-semibold text-[#09090B] mb-1" style={{ fontFamily: 'Outfit, sans-serif' }}>
                  {uploading ? 'Yükleniyor...' : 'Dosya Yükle'}
                </h3>
                <p className="text-[#52525B] text-base">
                  PDF veya PPTX dosyanızı buraya sürükleyin ya da tıklayarak seçin
                </p>
              </div>
            </label>
          </div>
        </div>

        {/* Categories Section */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-2xl font-bold text-[#09090B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                Kategoriler
              </h2>
              <p className="text-xs text-[#52525B] mt-1" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                İpucu: Dosyaları kategori sekmesine sürükleyerek taşıyabilirsiniz
              </p>
            </div>
            <Dialog open={categoryDialogOpen} onOpenChange={setCategoryDialogOpen}>
              <DialogTrigger asChild>
                <Button
                  data-testid="create-category-button"
                  className="bg-[#002FA7] hover:bg-[#002277] text-white"
                >
                  <FolderPlus className="w-4 h-4 mr-2" />
                  Yeni Kategori
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Yeni Kategori Oluştur</DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-4">
                  <div>
                    <label className="text-sm font-medium text-[#09090B] mb-2 block">Kategori Adı</label>
                    <Input
                      data-testid="category-name-input"
                      value={newCategoryName}
                      onChange={(e) => setNewCategoryName(e.target.value)}
                      placeholder="örn. Matematik, Fizik, Tarih"
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium text-[#09090B] mb-2 block">Renk</label>
                    <div className="flex flex-wrap gap-2">
                      {CATEGORY_COLORS.map(color => (
                        <button
                          key={color}
                          data-testid={`color-${color}`}
                          type="button"
                          className={`w-10 h-10 rounded-md transition-all ${
                            newCategoryColor === color ? 'ring-2 ring-offset-2 ring-[#09090B]' : ''
                          }`}
                          style={{ backgroundColor: color }}
                          onClick={() => setNewCategoryColor(color)}
                        />
                      ))}
                    </div>
                  </div>
                </div>
                <DialogFooter>
                  <Button
                    data-testid="save-category-button"
                    onClick={handleCreateCategory}
                    className="bg-[#002FA7] hover:bg-[#002277] text-white"
                  >
                    Oluştur
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              data-testid="filter-all"
              onClick={() => setSelectedFilter('all')}
              className={`px-4 py-2 rounded-md border transition-all duration-200 ${
                selectedFilter === 'all'
                  ? 'bg-[#002FA7] text-white border-[#002FA7]'
                  : 'bg-white text-[#09090B] border-[#E4E4E7] hover:border-[#002FA7]'
              }`}
            >
              Tümü ({files.length})
            </button>
            <button
              data-testid="filter-uncategorized"
              onClick={() => setSelectedFilter('uncategorized')}
              onDragOver={(e) => handleCategoryDragOver(e, 'uncategorized')}
              onDragLeave={handleCategoryDragLeave}
              onDrop={(e) => handleCategoryDrop(e, 'uncategorized')}
              className={`px-4 py-2 rounded-md border transition-all duration-200 ${
                dragOverCategory === 'uncategorized'
                  ? 'bg-[#FFCC00] border-[#FFCC00] text-[#09090B] scale-105'
                  : selectedFilter === 'uncategorized'
                  ? 'bg-[#002FA7] text-white border-[#002FA7]'
                  : 'bg-white text-[#09090B] border-[#E4E4E7] hover:border-[#002FA7]'
              }`}
            >
              Kategorisiz ({files.filter(f => !f.category_id).length})
            </button>
            {categories.map(cat => (
              <div key={cat.id} className="relative group">
                <button
                  data-testid={`filter-category-${cat.id}`}
                  onClick={() => setSelectedFilter(cat.id)}
                  onDragOver={(e) => handleCategoryDragOver(e, cat.id)}
                  onDragLeave={handleCategoryDragLeave}
                  onDrop={(e) => handleCategoryDrop(e, cat.id)}
                  className={`px-4 py-2 pr-10 rounded-md border transition-all duration-200 flex items-center gap-2 ${
                    dragOverCategory === cat.id
                      ? 'border-transparent text-white scale-105 shadow-lg'
                      : selectedFilter === cat.id
                      ? 'text-white border-transparent'
                      : 'bg-white text-[#09090B] border-[#E4E4E7] hover:border-[#002FA7]'
                  }`}
                  style={
                    dragOverCategory === cat.id || selectedFilter === cat.id
                      ? { backgroundColor: cat.color }
                      : {}
                  }
                >
                  <Folder className="w-4 h-4" />
                  {cat.name} ({files.filter(f => f.category_id === cat.id).length})
                </button>
                <button
                  data-testid={`delete-category-${cat.id}`}
                  onClick={(e) => handleDeleteCategory(cat.id, e)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <X className="w-4 h-4 text-[#EF4444]" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Files List */}
        <div>
          <h2 className="text-2xl font-bold text-[#09090B] mb-6" style={{ fontFamily: 'Outfit, sans-serif' }}>
            Yüklenen Dosyalar
          </h2>
          
          {filteredFiles.length === 0 ? (
            <div className="text-center py-12 border border-dashed border-[#E4E4E7] rounded-lg">
              <FileText className="w-16 h-16 text-[#52525B] mx-auto mb-4 opacity-30" />
              <p className="text-[#52525B] text-lg">
                {files.length === 0 ? 'Henüz dosya yüklenmemiş' : 'Bu kategoride dosya yok'}
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredFiles.map((file) => (
                <Card
                  key={file.id}
                  data-testid={`file-card-${file.id}`}
                  draggable
                  onDragStart={(e) => handleFileDragStart(e, file.id)}
                  onDragEnd={handleFileDragEnd}
                  className={`border border-[#E4E4E7] hover:border-[#002FA7] transition-all duration-200 cursor-pointer ${
                    draggedFileId === file.id ? 'opacity-40' : ''
                  }`}
                  onClick={() => navigate(`/file/${file.id}`)}
                  style={{ cursor: draggedFileId === file.id ? 'grabbing' : 'grab' }}
                >
                  <CardContent className="p-6">
                    <div className="flex items-start mb-4">
                      <FileText className="w-8 h-8 text-[#002FA7] mr-3 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-[#09090B] text-lg mb-1 truncate" style={{ fontFamily: 'Outfit, sans-serif' }}>
                          {file.filename}
                        </h3>
                        <p className="text-sm text-[#52525B]">
                          {file.file_type.toUpperCase()} • {new Date(file.upload_date).toLocaleDateString('tr-TR')}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2 mt-4">
                      {file.category_name && (
                        <span
                          className="px-2 py-1 text-white text-xs rounded-md flex items-center gap-1"
                          style={{
                            backgroundColor: categories.find(c => c.id === file.category_id)?.color || '#002FA7',
                            fontFamily: 'IBM Plex Sans, sans-serif'
                          }}
                        >
                          <Folder className="w-3 h-3" />
                          {file.category_name}
                        </span>
                      )}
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
