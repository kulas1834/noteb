import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, Volume2, FileQuestion, Loader2, Play, Pause, Trash2, RefreshCw } from 'lucide-react';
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
  const [questionCount, setQuestionCount] = useState('20');
  const [selectedVoice, setSelectedVoice] = useState('tr-TR-EmelNeural');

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
      toast.error('Kategori güncellenemedi');
    }
  };

  const fetchAudio = async () => {
    try {
      const response = await axios.get(`${API}/audio/${fileId}`);
      setAudioUrl(response.data.audio_url);
    } catch (error) {
      // Audio not generated yet
    }
  };

  const fetchQuiz = async () => {
    try {
      const response = await axios.get(`${API}/quiz/${fileId}`);
      setQuiz(response.data);
    } catch (error) {
      // Quiz not generated yet
    }
  };

  const handleGenerateAudio = async () => {
    setLoadingAudio(true);
    try {
      const response = await axios.post(`${API}/generate-audio/${fileId}?voice=${selectedVoice}`);
      setAudioUrl(response.data.audio_url);
      toast.success('Ses başarıyla oluşturuldu!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Ses oluşturulamadı');
    } finally {
      setLoadingAudio(false);
    }
  };

  const handleRegenerateAudio = async () => {
    if (!window.confirm('Mevcut ses yeniden oluşturulacak. Devam edilsin mi?')) return;
    setLoadingAudio(true);
    setAudioUrl(null);
    try {
      const response = await axios.post(`${API}/generate-audio/${fileId}?voice=${selectedVoice}`);
      setAudioUrl(response.data.audio_url);
      toast.success('Ses yeniden oluşturuldu!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Ses oluşturulamadı');
    } finally {
      setLoadingAudio(false);
    }
  };

  const handleGenerateQuiz = async () => {
    setLoadingQuiz(true);
    try {
      const response = await axios.post(`${API}/generate-quiz/${fileId}?count=${questionCount}`);
      setQuiz(response.data);
      setSelectedAnswers({});
      setShowResults(false);
      toast.success('Sorular başarıyla oluşturuldu!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Sorular oluşturulamadı');
    } finally {
      setLoadingQuiz(false);
    }
  };

  const handleRegenerateQuiz = async () => {
    if (!window.confirm('Mevcut sorular silinerek yeni sorular oluşturulacak. Devam edilsin mi?')) {
      return;
    }
    setLoadingQuiz(true);
    try {
      const response = await axios.post(`${API}/regenerate-quiz/${fileId}?count=${questionCount}`);
      setQuiz(response.data);
      setSelectedAnswers({});
      setShowResults(false);
      toast.success('Sorular yenilendi!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Sorular yenilenemedi');
    } finally {
      setLoadingQuiz(false);
    }
  };

  const togglePlay = () => {
    if (audioRef.current) {
      if (isPlaying) audioRef.current.pause();
      else audioRef.current.play();
      setIsPlaying(!isPlaying);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) setCurrentTime(audioRef.current.currentTime);
  };

  const handleLoadedMetadata = () => {
    if (audioRef.current) setDuration(audioRef.current.duration);
  };

  const handleProgressClick = (e) => {
    if (audioRef.current && duration) {
      const rect = e.currentTarget.getBoundingClientRect();
      const x = e.clientX - rect.left;
      audioRef.current.currentTime = (x / rect.width) * duration;
    }
  };

  const formatTime = (time) => {
    if (!time || isNaN(time)) return '0:00';
    const m = Math.floor(time / 60);
    const s = Math.floor(time % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  const handleAnswerSelect = (qIdx, oIdx) => {
    if (showResults) return;
    setSelectedAnswers({ ...selectedAnswers, [qIdx]: oIdx });
  };

  const handleSubmitQuiz = async () => {
    setShowResults(true);
    const correct = quiz.questions.filter((q, i) => selectedAnswers[i] === q.correct_answer).length;
    
    // Save attempt to backend for stats
    try {
      const answers = Array.from({ length: quiz.questions.length }, (_, i) => selectedAnswers[i] ?? -1);
      await axios.post(`${API}/quiz-attempts`, {
        file_id: fileId,
        answers,
        correct_count: correct,
        total_count: quiz.questions.length
      });
    } catch (error) {
      console.error('Sınav kaydedilemedi:', error);
    }
    
    toast.success(`Sonuç: ${correct} / ${quiz.questions.length} doğru!`);
  };

  const handleDeleteFile = async () => {
    if (!window.confirm('Bu dosyayı silmek istediğinizden emin misiniz?')) return;
    try {
      await axios.delete(`${API}/files/${fileId}`);
      toast.success('Dosya silindi');
      navigate('/');
    } catch (error) {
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
      <header className="border-b border-[#E4E4E7] bg-white sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center min-w-0 flex-1">
              <Button
                data-testid="back-button"
                variant="ghost"
                onClick={() => navigate('/')}
                className="mr-4 flex-shrink-0"
              >
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div className="min-w-0">
                <h1 className="text-2xl font-bold text-[#09090B] truncate" style={{ fontFamily: 'Outfit, sans-serif' }}>
                  {fileDetails.filename}
                </h1>
                <p className="text-sm text-[#52525B]">
                  {fileDetails.file_type.toUpperCase()} • {new Date(fileDetails.upload_date).toLocaleDateString('tr-TR')}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3 flex-shrink-0">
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
              >
                <Trash2 className="w-4 h-4 mr-2" />
                Sil
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        <Tabs defaultValue="content" className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-8">
            <TabsTrigger value="content" data-testid="tab-content">İçerik</TabsTrigger>
            <TabsTrigger value="audio" data-testid="tab-audio">Sesli Anlatım</TabsTrigger>
            <TabsTrigger value="quiz" data-testid="tab-quiz">Sınav Soruları</TabsTrigger>
          </TabsList>

          <TabsContent value="content">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Ders Notları</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="whitespace-pre-wrap text-base leading-relaxed text-[#09090B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                  {fileDetails.extracted_text}
                </pre>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="audio">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <div className="flex items-center justify-between flex-wrap gap-3">
                  <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Sesli Anlatım (Microsoft Neural - Podcast Kalitesi)</CardTitle>
                  {audioUrl && (
                    <Button
                      data-testid="regenerate-audio-button"
                      onClick={handleRegenerateAudio}
                      disabled={loadingAudio}
                      variant="outline"
                      className="border-[#002FA7] text-[#002FA7] hover:bg-[#002FA7] hover:text-white"
                    >
                      {loadingAudio ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <>
                          <RefreshCw className="w-4 h-4 mr-2" />
                          Yeniden Oluştur
                        </>
                      )}
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {!audioUrl ? (
                  <div className="text-center py-12">
                    <Volume2 className="w-16 h-16 text-[#52525B] mx-auto mb-4" />
                    <p className="text-[#52525B] mb-6">Henüz ses oluşturulmamış</p>
                    
                    <div className="max-w-xs mx-auto mb-6">
                      <label className="text-sm font-medium text-[#09090B] mb-2 block text-left">Ses Seçimi</label>
                      <Select value={selectedVoice} onValueChange={setSelectedVoice}>
                        <SelectTrigger data-testid="voice-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="tr-TR-EmelNeural">Emel (Kadın - Türkçe)</SelectItem>
                          <SelectItem value="tr-TR-AhmetNeural">Ahmet (Erkek - Türkçe)</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    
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
                    <p className="text-[#52525B]">Ders notlarınız podcast kalitesinde seslendirildi. Aşağıdaki oynatıcıdan dinleyebilirsiniz.</p>
                    <div className="flex items-center gap-3">
                      <label className="text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Ses:</label>
                      <Select value={selectedVoice} onValueChange={setSelectedVoice}>
                        <SelectTrigger className="w-64" data-testid="voice-select-loaded">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="tr-TR-EmelNeural">Emel (Kadın - Türkçe)</SelectItem>
                          <SelectItem value="tr-TR-AhmetNeural">Ahmet (Erkek - Türkçe)</SelectItem>
                        </SelectContent>
                      </Select>
                      <span className="text-xs text-[#52525B]">Sesi değiştirmek için "Yeniden Oluştur"a tıklayın</span>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="quiz">
            <Card className="border border-[#E4E4E7]">
              <CardHeader>
                <div className="flex items-center justify-between flex-wrap gap-3">
                  <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>
                    Sınav Soruları {quiz && `(${quiz.count || quiz.questions.length} Soru)`}
                  </CardTitle>
                  {quiz && (
                    <div className="flex items-center gap-2">
                      <Select value={questionCount} onValueChange={setQuestionCount}>
                        <SelectTrigger className="w-32" data-testid="question-count-select-regen">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="10">10 Soru</SelectItem>
                          <SelectItem value="20">20 Soru</SelectItem>
                          <SelectItem value="30">30 Soru</SelectItem>
                        </SelectContent>
                      </Select>
                      <Button
                        data-testid="regenerate-quiz-button"
                        onClick={handleRegenerateQuiz}
                        disabled={loadingQuiz}
                        variant="outline"
                        className="border-[#002FA7] text-[#002FA7] hover:bg-[#002FA7] hover:text-white"
                      >
                        {loadingQuiz ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <>
                            <RefreshCw className="w-4 h-4 mr-2" />
                            Soruları Yenile
                          </>
                        )}
                      </Button>
                    </div>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {!quiz ? (
                  <div className="text-center py-12">
                    <FileQuestion className="w-16 h-16 text-[#52525B] mx-auto mb-4" />
                    <p className="text-[#52525B] mb-6">Henüz soru oluşturulmamış</p>
                    
                    <div className="max-w-xs mx-auto mb-6">
                      <label className="text-sm font-medium text-[#09090B] mb-2 block text-left">Soru Sayısı</label>
                      <Select value={questionCount} onValueChange={setQuestionCount}>
                        <SelectTrigger data-testid="question-count-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="10">10 Soru</SelectItem>
                          <SelectItem value="20">20 Soru</SelectItem>
                          <SelectItem value="30">30 Soru</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <Button
                      data-testid="generate-quiz-button"
                      onClick={handleGenerateQuiz}
                      disabled={loadingQuiz}
                      className="bg-[#002FA7] hover:bg-[#002277] text-white"
                    >
                      {loadingQuiz ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Oluşturuluyor...
                        </>
                      ) : (
                        `${questionCount} Soru Oluştur`
                      )}
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {quiz.questions.map((q, qIdx) => (
                      <div key={qIdx} className="border border-[#E4E4E7] rounded-lg p-6">
                        <h3 className="font-semibold text-lg mb-4" style={{ fontFamily: 'Outfit, sans-serif' }}>
                          {qIdx + 1}. {q.question}
                        </h3>
                        <div className="space-y-2">
                          {q.options.map((option, oIdx) => {
                            const isSelected = selectedAnswers[qIdx] === oIdx;
                            const isCorrect = q.correct_answer === oIdx;
                            const showCorrect = showResults && isCorrect;
                            const showIncorrect = showResults && isSelected && !isCorrect;
                            return (
                              <div
                                key={oIdx}
                                data-testid={`quiz-option-${qIdx}-${oIdx}`}
                                className={`quiz-option rounded-md p-4 ${
                                  showCorrect ? 'correct' :
                                  showIncorrect ? 'incorrect' :
                                  isSelected ? 'selected' : ''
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
                          {quiz.questions.filter((q, i) => selectedAnswers[i] === q.correct_answer).length} / {quiz.questions.length} doğru
                        </p>
                        <p className="text-lg text-[#52525B] mt-2">
                          Başarı Oranı: {Math.round((quiz.questions.filter((q, i) => selectedAnswers[i] === q.correct_answer).length / quiz.questions.length) * 100)}%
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
