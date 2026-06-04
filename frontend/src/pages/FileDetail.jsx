import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, Volume2, FileQuestion, Loader2, Play, Pause, Trash2, Folder } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { toast } from 'sonner';
import { Progress } from '@/components/ui/progress';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const FileDetail = () => {
  const { fileId } = useParams();
  const navigate = useNavigate();
  const audioRef = useRef(null);
  
  const [fileDetails, setFileDetails] = useState(null);
  const [categories, setCategories] = useState([]);
  const [audioUrl, setAudioUrl] = useState(null);
  const [quiz, setQuiz] = useState(null);
  const [loadingAudio, setLoadingAudio] = useState(false);
  const [loadingQuiz, setLoadingQuiz] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [showResults, setShowResults] = useState(false);

  useEffect(() => {
    fetchFileDetails();
    fetchAudio();
    fetchQuiz();
    fetchCategories();
  }, [fileId]);

  const fetchFileDetails = async () => {
    try {
      const response = await axios.get(`${API}/files/${fileId}`);
      setFileDetails(response.data);
    } catch (error) {
      console.error('Dosya detayları yüklenirken hata:', error);
      toast.error('Dosya detayları yüklenemedi');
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

  const handleCategoryChange = async (categoryId) => {
    try {
      const value = categoryId === 'none' ? null : categoryId;
      const url = value
        ? `${API}/files/${fileId}/category?category_id=${value}`
        : `${API}/files/${fileId}/category`;
      await axios.patch(url);
      setFileDetails({ ...fileDetails, category_id: value });
      toast.success('Kategori güncellendi');
    } catch (error) {
      console.error('Kategori güncelleme hatası:', error);
      toast.error('Kategori güncellenemedi');
    }
  };

  const fetchAudio = async () => {
    try {
      const response = await axios.get(`${API}/audio/${fileId}`);
      setAudioUrl(response.data.audio_url);
    } catch (error) {
      // Audio not generated yet
      console.log('Ses henüz oluşturulmamış');
    }
  };

  const fetchQuiz = async () => {
    try {
      const response = await axios.get(`${API}/quiz/${fileId}`);
      setQuiz(response.data);
    } catch (error) {
      // Quiz not generated yet
      console.log('Sınav henüz oluşturulmamış');
    }
  };

  const handleGenerateAudio = async () => {
    setLoadingAudio(true);
    try {
      const response = await axios.post(`${API}/generate-audio/${fileId}`);
      setAudioUrl(response.data.audio_url);
      toast.success('Ses başarıyla oluşturuldu!');
    } catch (error) {
      console.error('Ses oluşturma hatası:', error);
      toast.error(error.response?.data?.detail || 'Ses oluşturulamadı');
    } finally {
      setLoadingAudio(false);
    }
  };

  const handleGenerateQuiz = async () => {
    setLoadingQuiz(true);
    try {
      const response = await axios.post(`${API}/generate-quiz/${fileId}`);
      setQuiz(response.data);
      toast.success('Sorular başarıyla oluşturuldu!');
    } catch (error) {
      console.error('Soru oluşturma hatası:', error);
      toast.error(error.response?.data?.detail || 'Sorular oluşturulamadı');
    } finally {
      setLoadingQuiz(false);
    }
  };

  const togglePlay = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration);
    }
  };

  const handleProgressClick = (e) => {
    if (audioRef.current) {
      const rect = e.currentTarget.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const percentage = x / rect.width;
      audioRef.current.currentTime = percentage * duration;
    }
  };

  const formatTime = (time) => {
    if (!time || isNaN(time)) return '0:00';
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  const handleAnswerSelect = (questionIndex, optionIndex) => {
    if (showResults) return;
    setSelectedAnswers({
      ...selectedAnswers,
      [questionIndex]: optionIndex
    });
  };

  const handleSubmitQuiz = () => {
    setShowResults(true);
    const correctCount = quiz.questions.filter(
      (q, idx) => selectedAnswers[idx] === q.correct_answer
    ).length;
    toast.success(`Sonuç: ${correctCount} / ${quiz.questions.length} doğru!`);
  };

  const handleDeleteFile = async () => {
    if (!window.confirm('Bu dosyayı silmek istediğinizden emin misiniz?')) {
      return;
    }
    
    try {
      await axios.delete(`${API}/files/${fileId}`);
      toast.success('Dosya silindi');
      navigate('/');
    } catch (error) {
      console.error('Silme hatası:', error);
      toast.error('Dosya silinemedi');
    }
  };

  if (!fileDetails) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center">
        <Loader2 className="w-12 h-12 text-[#002FA7] animate-spin" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white pb-32">
      {/* Header */}
      <header className="border-b border-[#E4E4E7] bg-white sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <Button
                data-testid="back-button"
                variant="ghost"
                onClick={() => navigate('/')}
                className="mr-4"
              >
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div>
                <h1 className="text-2xl font-bold text-[#09090B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                  {fileDetails.filename}
                </h1>
                <p className="text-sm text-[#52525B]">
                  {fileDetails.file_type.toUpperCase()} • {new Date(fileDetails.upload_date).toLocaleDateString('tr-TR')}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Select
                value={fileDetails.category_id || 'none'}
                onValueChange={handleCategoryChange}
              >
                <SelectTrigger className="w-48" data-testid="category-select">
                  <SelectValue placeholder="Kategori seç" />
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
              <Button
                data-testid="delete-file-button"
                variant="destructive"
                onClick={handleDeleteFile}
                className="flex items-center gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Sil
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        <Tabs defaultValue="content" className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-8">
            <TabsTrigger value="content" data-testid="tab-content">İçerik</TabsTrigger>
            <TabsTrigger value="audio" data-testid="tab-audio">Sesli Anlatım</TabsTrigger>
            <TabsTrigger value="quiz" data-testid="tab-quiz">Sınav Soruları</TabsTrigger>
          </TabsList>

          {/* Content Tab */}
          <TabsContent value="content">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Ders Notları</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="prose max-w-none">
                  <pre className="whitespace-pre-wrap text-base leading-relaxed text-[#09090B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                    {fileDetails.extracted_text}
                  </pre>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Audio Tab */}
          <TabsContent value="audio">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Sesli Anlatım</CardTitle>
              </CardHeader>
              <CardContent>
                {!audioUrl ? (
                  <div className="text-center py-12">
                    <Volume2 className="w-16 h-16 text-[#52525B] mx-auto mb-4" />
                    <p className="text-[#52525B] mb-6">Henüz ses oluşturulmamış</p>
                    <Button
                      data-testid="generate-audio-button"
                      onClick={handleGenerateAudio}
                      disabled={loadingAudio}
                      className="bg-[#002FA7] hover:bg-[#002277] text-white"
                    >
                      {loadingAudio ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Oluşturuluyor...
                        </>
                      ) : (
                        'Sesli Anlatım Oluştur'
                      )}
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <p className="text-[#52525B]">Ders notlarınız seslendirildi. Aşağıdaki oynatıcıdan dinleyebilirsiniz.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Quiz Tab */}
          <TabsContent value="quiz">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Sınav Soruları (20 Soru)</CardTitle>
              </CardHeader>
              <CardContent>
                {!quiz ? (
                  <div className="text-center py-12">
                    <FileQuestion className="w-16 h-16 text-[#52525B] mx-auto mb-4" />
                    <p className="text-[#52525B] mb-6">Henüz soru oluşturulmamış</p>
                    <Button
                      data-testid="generate-quiz-button"
                      onClick={handleGenerateQuiz}
                      disabled={loadingQuiz}
                      className="bg-[#002FA7] hover:bg-[#002277] text-white"
                    >
                      {loadingQuiz ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Oluşturuluyor... (Bu işlem 1-2 dakika sürebilir)
                        </>
                      ) : (
                        '20 Soru Oluştur'
                      )}
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {quiz.questions.map((question, qIdx) => (
                      <div key={qIdx} className="border border-[#E4E4E7] rounded-lg p-6">
                        <h3 className="font-semibold text-lg mb-4" style={{ fontFamily: 'Outfit, sans-serif' }}>
                          {qIdx + 1}. {question.question}
                        </h3>
                        <div className="space-y-2">
                          {question.options.map((option, oIdx) => {
                            const isSelected = selectedAnswers[qIdx] === oIdx;
                            const isCorrect = question.correct_answer === oIdx;
                            const showCorrect = showResults && isCorrect;
                            const showIncorrect = showResults && isSelected && !isCorrect;
                            
                            return (
                              <div
                                key={oIdx}
                                data-testid={`quiz-option-${qIdx}-${oIdx}`}
                                className={`quiz-option rounded-md p-4 ${
                                  showCorrect
                                    ? 'correct'
                                    : showIncorrect
                                    ? 'incorrect'
                                    : isSelected
                                    ? 'selected'
                                    : ''
                                }`}
                                onClick={() => handleAnswerSelect(qIdx, oIdx)}
                              >
                                <span className="font-medium mr-2">{String.fromCharCode(65 + oIdx)})</span>
                                {option}
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    ))}
                    
                    {!showResults && (
                      <Button
                        data-testid="submit-quiz-button"
                        onClick={handleSubmitQuiz}
                        className="w-full bg-[#002FA7] hover:bg-[#002277] text-white"
                        disabled={Object.keys(selectedAnswers).length === 0}
                      >
                        Sınavı Tamamla
                      </Button>
                    )}
                    
                    {showResults && (
                      <div className="text-center p-6 bg-[#F4F4F5] rounded-lg">
                        <h3 className="text-2xl font-bold text-[#002FA7] mb-2" style={{ fontFamily: 'Outfit, sans-serif' }}>
                          Sonuç
                        </h3>
                        <p className="text-xl text-[#09090B]">
                          {quiz.questions.filter((q, idx) => selectedAnswers[idx] === q.correct_answer).length} / {quiz.questions.length} doğru
                        </p>
                        <p className="text-lg text-[#52525B] mt-2">
                          Başarı Oranı: {Math.round((quiz.questions.filter((q, idx) => selectedAnswers[idx] === q.correct_answer).length / quiz.questions.length) * 100)}%
                        </p>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>

      {/* Audio Player - Sticky Bottom */}
      {audioUrl && (
        <div className="audio-player" data-testid="audio-player">
          <div className="max-w-7xl mx-auto">
            <audio
              ref={audioRef}
              src={audioUrl}
              onTimeUpdate={handleTimeUpdate}
              onLoadedMetadata={handleLoadedMetadata}
              onEnded={() => setIsPlaying(false)}
            />
            <div className="flex items-center gap-4">
              <Button
                data-testid="play-pause-button"
                onClick={togglePlay}
                size="icon"
                className="bg-[#002FA7] hover:bg-[#002277] text-white"
              >
                {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
              </Button>
              <div className="flex-1">
                <div 
                  className="h-2 bg-[#E4E4E7] rounded-full cursor-pointer overflow-hidden"
                  onClick={handleProgressClick}
                >
                  <div 
                    className="h-full bg-[#002FA7] transition-all"
                    style={{ width: `${duration ? (currentTime / duration) * 100 : 0}%` }}
                  />
                </div>
                <div className="flex justify-between text-xs text-[#52525B] mt-1">
                  <span>{formatTime(currentTime)}</span>
                  <span>{formatTime(duration)}</span>
                </div>
              </div>
              <Volume2 className="w-5 h-5 text-[#002FA7]" />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default FileDetail;