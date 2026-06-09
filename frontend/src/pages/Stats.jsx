import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  BarChart3, FileText, FolderTree, Mic, BookOpenCheck, Target,
  TrendingUp, Award, AlertCircle, Calendar, ArrowLeft, Loader2, Trophy,
  Flame, CalendarCheck, Clock
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, Legend
} from 'recharts';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const StatCard = ({ icon: Icon, label, value, sub, color = '#002FA7', testId }) => (
  <Card className="border border-[#E4E4E7]" data-testid={testId}>
    <CardContent className="p-6">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#52525B] mb-2" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
            {label}
          </p>
          <p className="text-3xl font-black text-[#09090B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
            {value}
          </p>
          {sub && <p className="text-sm text-[#52525B] mt-1">{sub}</p>}
        </div>
        <div
          className="w-12 h-12 rounded-md flex items-center justify-center flex-shrink-0"
          style={{ backgroundColor: `${color}15` }}
        >
          <Icon className="w-6 h-6" style={{ color }} />
        </div>
      </div>
    </CardContent>
  </Card>
);

const Stats = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStats(response.data);
    } catch (error) {
      toast.error('İstatistikler yüklenemedi');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center">
        <Loader2 className="w-12 h-12 text-[#002FA7] animate-spin" />
      </div>
    );
  }

  if (!stats) return null;

  const { overview, streak, files_per_category, category_performance, recent_attempts, score_timeline, activity_timeline, top_files } = stats;
  const hasData = overview.total_files > 0 || overview.total_quiz_attempts > 0;

  const pieColors = files_per_category.map(c => c.color);

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-[#E4E4E7] bg-white sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center">
            <Button
              data-testid="back-to-dashboard-button"
              variant="ghost"
              onClick={() => navigate('/')}
              className="mr-4"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div>
              <h1 className="text-3xl font-black text-[#002FA7]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                Çalışma İstatistikleri
              </h1>
              <p className="text-sm text-[#52525B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                Performansınızı detaylı olarak görüntüleyin
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        {!hasData ? (
          <Card className="border border-[#E4E4E7]">
            <CardContent className="p-12 text-center">
              <BarChart3 className="w-16 h-16 text-[#52525B] mx-auto mb-4 opacity-30" />
              <h2 className="text-2xl font-bold text-[#09090B] mb-2" style={{ fontFamily: 'Outfit, sans-serif' }}>
                Henüz yeterli veri yok
              </h2>
              <p className="text-[#52525B] mb-6">
                Dosya yükleyin, sınav çözün ve istatistiklerinizi burada görün
              </p>
              <Button onClick={() => navigate('/')} className="bg-[#002FA7] hover:bg-[#002277] text-white">
                Dashboard'a Git
              </Button>
            </CardContent>
          </Card>
        ) : (
          <>
            {/* Streak Widget - Hero */}
            {streak && (
              <section data-testid="streak-widget">
                <Card className={`border-2 ${
                  streak.status === 'active' ? 'border-[#F97316]' :
                  streak.status === 'at_risk' ? 'border-[#FFCC00]' :
                  'border-[#E4E4E7]'
                }`}>
                  <CardContent className="p-6">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                      {/* Current Streak - Hero */}
                      <div className="md:col-span-1 flex items-center gap-4">
                        <div className={`relative w-20 h-20 rounded-lg flex items-center justify-center ${
                          streak.current_streak > 0 ? 'bg-gradient-to-br from-[#F97316] to-[#EF4444]' : 'bg-[#F4F4F5]'
                        }`}>
                          <Flame 
                            className={`w-12 h-12 ${streak.current_streak > 0 ? 'text-white' : 'text-[#52525B]'}`}
                            strokeWidth={streak.current_streak > 0 ? 2.5 : 2}
                          />
                          {streak.status === 'active' && streak.current_streak >= 3 && (
                            <div className="absolute -top-2 -right-2 bg-[#FFCC00] text-[#09090B] text-xs font-black px-2 py-1 rounded-full">
                              🔥
                            </div>
                          )}
                        </div>
                        <div>
                          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                            Mevcut Seri
                          </p>
                          <p className="text-5xl font-black text-[#09090B] leading-none" style={{ fontFamily: 'Outfit, sans-serif' }} data-testid="current-streak-value">
                            {streak.current_streak}
                          </p>
                          <p className="text-sm text-[#52525B] mt-1">
                            {streak.current_streak === 1 ? 'gün' : 'gün'}
                          </p>
                        </div>
                      </div>

                      {/* Status Message */}
                      <div className="md:col-span-1 flex flex-col justify-center">
                        {streak.status === 'active' && streak.current_streak > 0 && (
                          <>
                            <p className="text-lg font-bold text-[#22C55E]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                              🎉 Harika gidiyorsun!
                            </p>
                            <p className="text-sm text-[#52525B] mt-1">
                              Bugün çalışmaya devam ettin. Serini sürdür!
                            </p>
                          </>
                        )}
                        {streak.status === 'at_risk' && (
                          <>
                            <p className="text-lg font-bold text-[#F97316]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                              ⚠️ Serin tehlikede!
                            </p>
                            <p className="text-sm text-[#52525B] mt-1">
                              Bugün bir sınav çöz, {streak.current_streak} günlük serini koru!
                            </p>
                          </>
                        )}
                        {streak.status === 'broken' && streak.longest_streak > 0 && (
                          <>
                            <p className="text-lg font-bold text-[#52525B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                              Yeni bir seri başlat!
                            </p>
                            <p className="text-sm text-[#52525B] mt-1">
                              Bugün bir sınav çözerek yeni bir seriye başla.
                            </p>
                          </>
                        )}
                        {streak.status === 'broken' && streak.longest_streak === 0 && (
                          <>
                            <p className="text-lg font-bold text-[#002FA7]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                              İlk serini başlat!
                            </p>
                            <p className="text-sm text-[#52525B] mt-1">
                              Bir sınav çözerek çalışma serine başla.
                            </p>
                          </>
                        )}
                      </div>

                      {/* Stats */}
                      <div className="md:col-span-1 grid grid-cols-2 gap-3">
                        <div className="bg-[#F4F4F5] rounded-md p-3" data-testid="longest-streak">
                          <div className="flex items-center gap-2 mb-1">
                            <Trophy className="w-4 h-4 text-[#FFCC00]" />
                            <p className="text-xs font-bold uppercase tracking-wider text-[#52525B]">En Uzun</p>
                          </div>
                          <p className="text-2xl font-black text-[#09090B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                            {streak.longest_streak}
                          </p>
                          <p className="text-xs text-[#52525B]">gün</p>
                        </div>
                        <div className="bg-[#F4F4F5] rounded-md p-3" data-testid="total-study-days">
                          <div className="flex items-center gap-2 mb-1">
                            <CalendarCheck className="w-4 h-4 text-[#22C55E]" />
                            <p className="text-xs font-bold uppercase tracking-wider text-[#52525B]">Toplam</p>
                          </div>
                          <p className="text-2xl font-black text-[#09090B]" style={{ fontFamily: 'Outfit, sans-serif' }}>
                            {streak.total_study_days}
                          </p>
                          <p className="text-xs text-[#52525B]">çalışma günü</p>
                        </div>
                      </div>
                    </div>

                    {/* Achievement Badges */}
                    {streak.longest_streak >= 3 && (
                      <div className="mt-6 pt-6 border-t border-[#E4E4E7]">
                        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#52525B] mb-3" style={{ fontFamily: 'IBM Plex Sans, sans-serif' }}>
                          Kazanılan Rozetler
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {streak.longest_streak >= 3 && (
                            <span className="px-3 py-1.5 bg-[#FFCC00] text-[#09090B] text-sm font-bold rounded-md flex items-center gap-1" data-testid="badge-3-days">
                              🔥 3 Gün Serisi
                            </span>
                          )}
                          {streak.longest_streak >= 7 && (
                            <span className="px-3 py-1.5 bg-[#F97316] text-white text-sm font-bold rounded-md flex items-center gap-1" data-testid="badge-7-days">
                              ⚡ Haftalık Şampiyon
                            </span>
                          )}
                          {streak.longest_streak >= 14 && (
                            <span className="px-3 py-1.5 bg-[#EF4444] text-white text-sm font-bold rounded-md flex items-center gap-1" data-testid="badge-14-days">
                              💎 İki Hafta Ustası
                            </span>
                          )}
                          {streak.longest_streak >= 30 && (
                            <span className="px-3 py-1.5 bg-gradient-to-r from-[#A855F7] to-[#EC4899] text-white text-sm font-bold rounded-md flex items-center gap-1" data-testid="badge-30-days">
                              👑 Aylık Efsane
                            </span>
                          )}
                          {streak.total_study_days >= 10 && (
                            <span className="px-3 py-1.5 bg-[#22C55E] text-white text-sm font-bold rounded-md flex items-center gap-1" data-testid="badge-10-study-days">
                              📚 Çalışkan Öğrenci
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </section>
            )}

            {/* Overview Stats */}
            <section>
              <h2 className="text-2xl font-bold text-[#09090B] mb-4" style={{ fontFamily: 'Outfit, sans-serif' }}>
                Genel Bakış
              </h2>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                <StatCard
                  icon={FileText}
                  label="Toplam Dosya"
                  value={overview.total_files}
                  sub={`${overview.pdf_count} PDF • ${overview.pptx_count} PPTX`}
                  color="#002FA7"
                  testId="stat-total-files"
                />
                <StatCard
                  icon={FolderTree}
                  label="Kategori"
                  value={overview.total_categories}
                  color="#A855F7"
                  testId="stat-categories"
                />
                <StatCard
                  icon={Mic}
                  label="Sesli Anlatım"
                  value={overview.total_audios}
                  sub="oluşturuldu"
                  color="#22C55E"
                  testId="stat-audios"
                />
                <StatCard
                  icon={BookOpenCheck}
                  label="Sınav Setleri"
                  value={overview.total_quizzes_generated}
                  sub="oluşturuldu"
                  color="#F97316"
                  testId="stat-quizzes"
                />
                <StatCard
                  icon={Target}
                  label="Toplam Sınav"
                  value={overview.total_quiz_attempts}
                  sub="çözüldü"
                  color="#06B6D4"
                  testId="stat-attempts"
                />
                <StatCard
                  icon={TrendingUp}
                  label="Genel Doğruluk"
                  value={`${overview.overall_accuracy}%`}
                  sub={`${overview.total_correct_answers}/${overview.total_questions_answered}`}
                  color="#22C55E"
                  testId="stat-accuracy"
                />
                <StatCard
                  icon={Award}
                  label="En İyi Skor"
                  value={`${overview.best_score}%`}
                  color="#FFCC00"
                  testId="stat-best"
                />
                <StatCard
                  icon={AlertCircle}
                  label="En Düşük Skor"
                  value={`${overview.worst_score}%`}
                  color="#EF4444"
                  testId="stat-worst"
                />
              </div>
            </section>

            {/* Charts Row */}
            <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Score Timeline */}
              {score_timeline.length > 0 && (
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Sınav Skorları (Son 30)</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={280}>
                      <LineChart data={score_timeline.map((s, i) => ({ ...s, index: i + 1 }))}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4E4E7" />
                        <XAxis dataKey="index" stroke="#52525B" />
                        <YAxis domain={[0, 100]} stroke="#52525B" />
                        <Tooltip
                          contentStyle={{ border: '1px solid #E4E4E7', borderRadius: '8px' }}
                          formatter={(value) => [`${value}%`, 'Skor']}
                          labelFormatter={(label) => `Sınav #${label}`}
                        />
                        <Line
                          type="monotone"
                          dataKey="score_percentage"
                          stroke="#002FA7"
                          strokeWidth={3}
                          dot={{ fill: '#002FA7', r: 4 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              )}

              {/* Files Per Category - Pie Chart */}
              {files_per_category.length > 0 && (
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Kategoriye Göre Dosya Dağılımı</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={280}>
                      <PieChart>
                        <Pie
                          data={files_per_category.filter(c => c.file_count > 0)}
                          dataKey="file_count"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          outerRadius={90}
                          label={(entry) => `${entry.name}: ${entry.file_count}`}
                        >
                          {files_per_category.filter(c => c.file_count > 0).map((c, i) => (
                            <Cell key={i} fill={c.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              )}

              {/* Category Performance */}
              {category_performance.length > 0 && (
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Kategoriye Göre Başarı</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={280}>
                      <BarChart data={category_performance}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4E4E7" />
                        <XAxis dataKey="name" stroke="#52525B" />
                        <YAxis domain={[0, 100]} stroke="#52525B" />
                        <Tooltip
                          contentStyle={{ border: '1px solid #E4E4E7', borderRadius: '8px' }}
                          formatter={(value, name) => name === 'accuracy' ? [`${value}%`, 'Doğruluk'] : [value, 'Sınav Sayısı']}
                        />
                        <Legend />
                        <Bar dataKey="accuracy" fill="#22C55E" name="Doğruluk %" />
                        <Bar dataKey="attempt_count" fill="#002FA7" name="Sınav Sayısı" />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              )}

              {/* Activity Timeline */}
              {activity_timeline.length > 0 && (
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Günlük Aktivite</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={280}>
                      <BarChart data={activity_timeline}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4E4E7" />
                        <XAxis dataKey="date" stroke="#52525B" tickFormatter={(d) => d.slice(5)} />
                        <YAxis stroke="#52525B" />
                        <Tooltip
                          contentStyle={{ border: '1px solid #E4E4E7', borderRadius: '8px' }}
                          labelFormatter={(d) => new Date(d).toLocaleDateString('tr-TR')}
                          formatter={(value) => [value, 'Sınav']}
                        />
                        <Bar dataKey="count" fill="#FFCC00" />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              )}
            </section>

            {/* Top Files */}
            {top_files.length > 0 && (
              <section>
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle className="flex items-center" style={{ fontFamily: 'Outfit, sans-serif' }}>
                      <Trophy className="w-5 h-5 mr-2 text-[#FFCC00]" />
                      En Çok Çalışılan Dosyalar
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      {top_files.map((f, i) => (
                        <div key={i} className="flex items-center justify-between p-3 bg-[#F4F4F5] rounded-md">
                          <div className="flex items-center">
                            <span className="font-black text-2xl text-[#002FA7] w-8" style={{ fontFamily: 'Outfit, sans-serif' }}>
                              #{i + 1}
                            </span>
                            <FileText className="w-5 h-5 text-[#52525B] mr-3" />
                            <span className="font-medium text-[#09090B]">{f.name}</span>
                          </div>
                          <span className="text-sm text-[#52525B] font-medium">{f.count} sınav</span>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </section>
            )}

            {/* Recent Attempts */}
            {recent_attempts.length > 0 && (
              <section>
                <Card className="border border-[#E4E4E7]">
                  <CardHeader>
                    <CardTitle className="flex items-center" style={{ fontFamily: 'Outfit, sans-serif' }}>
                      <Calendar className="w-5 h-5 mr-2 text-[#002FA7]" />
                      Son Sınavlar
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <table className="w-full" data-testid="recent-attempts-table">
                        <thead>
                          <tr className="border-b border-[#E4E4E7] text-left">
                            <th className="pb-3 text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Dosya</th>
                            <th className="pb-3 text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Kategori</th>
                            <th className="pb-3 text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Sonuç</th>
                            <th className="pb-3 text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Skor</th>
                            <th className="pb-3 text-xs font-bold uppercase tracking-[0.2em] text-[#52525B]">Tarih</th>
                          </tr>
                        </thead>
                        <tbody>
                          {recent_attempts.map((a) => (
                            <tr key={a.id} className="border-b border-[#E4E4E7] hover:bg-[#F4F4F5]">
                              <td className="py-3 font-medium text-[#09090B]">{a.file_name}</td>
                              <td className="py-3 text-[#52525B]">{a.category_name || '—'}</td>
                              <td className="py-3 text-[#52525B]">{a.correct_count}/{a.total_count}</td>
                              <td className="py-3">
                                <span
                                  className={`px-2 py-1 rounded-md text-xs font-bold text-white ${
                                    a.score_percentage >= 80 ? 'bg-[#22C55E]' :
                                    a.score_percentage >= 50 ? 'bg-[#FFCC00] text-[#09090B]' :
                                    'bg-[#EF4444]'
                                  }`}
                                >
                                  {a.score_percentage}%
                                </span>
                              </td>
                              <td className="py-3 text-[#52525B] text-sm">
                                {new Date(a.completed_at).toLocaleString('tr-TR')}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
};

export default Stats;
