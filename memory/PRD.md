# NoteB - Ürün Gereksinim Dokümanı (PRD)

## Orijinal Problem Statement
PPTX ve PDF ile var olan ders notlarımı yüklediğimde bana sesli olarak anlatabilecek bir web sitesi istiyorum. Birde bu PPTX ve PDF dosyalarının içeresindeki bilgilerle bana örnek 50 (sonradan 20 → parametreli 10/20/30) adet çoktan seçmeli sınav sorusu hazırlamış olsun. Web Sitesinin adı "NoteB" olsun.

## Kullanıcı Talepleri Zaman Çizelgesi
1. (Initial) NoteB + PDF/PPTX + TTS + 50 quiz
2. ElevenLabs anahtarı + soru sayısı 20 + kategori sistemi
3. Google TTS + JWT auth + parametreli 10/20/30 + regenerate + drag-drop
4. **Edge TTS (podcast kalitesi)** + quiz attempt geçmişi + şifre sıfırlama + **detaylı istatistikler dashboard'u**

## Mimari
- **Backend**: FastAPI + MongoDB + PyMuPDF + python-pptx + **edge-tts** (Microsoft Neural, ücretsiz, podcast kalitesi) + emergentintegrations (GPT-4o) + JWT/bcrypt
- **Frontend**: React + shadcn/ui + sonner + lucide-react + **recharts** + HTML5 native drag-drop
- **Auth**: JWT (7 gün), Authorization Bearer header

## Tamamlanan Özellikler (06.2026)
- [x] **JWT Authentication** (Register/Login/Logout/Me/ForgotPassword/ResetPassword)
- [x] **User Isolation** - Tüm endpoint'ler user_id scoped
- [x] PDF/PPTX yükleme, metin çıkarma, drag-drop
- [x] **Edge TTS (Microsoft Neural)** podcast kalitesinde sesli anlatım - Emel & Ahmet sesleri
- [x] Ses **yeniden oluşturma** (voice değiştirip yeniden üretme)
- [x] GPT-4o ile parametreli (10/20/30) çoktan seçmeli soru üretimi
- [x] Quiz **yeniden oluşturma** (regenerate)
- [x] Quiz çözme + **server-side tamper protection** (cheat-proof scoring)
- [x] **Quiz Attempt geçmişi** kaydetme & listeleme
- [x] **Kategori sistemi** + drag-and-drop ile dosya taşıma
- [x] **DETAYLI İSTATİSTİKLER DASHBOARD'U** (/stats):
  - 8 ana metrik kartı (toplam dosya/kategori/ses/quiz/sınav/doğruluk/en iyi-en düşük skor)
  - **LineChart**: Son 30 sınav skor trendi
  - **PieChart**: Kategoriye göre dosya dağılımı
  - **BarChart**: Kategoriye göre başarı + günlük aktivite
  - En çok çalışılan top 5 dosya
  - Son sınavlar tablosu (renkli skor badge'leri)
- [x] **Şifre Sıfırlama** akışı (forgot-password / reset-password sayfaları)
- [x] Sonner toast (bottom-right)

## Test Sonuçları (Iteration 5)
- Backend: **17/17 test geçti (%100)**
- Frontend: **%100 E2E** (kayıt → upload → ses → quiz → submit → istatistikler)
- Server-side tamper koruması verified (client cheat → server düzeltir)

## Bilinen Minor (Production Hardening)
- `forgot-password` response'ta `debug_token` var (production'da kaldırılmalı)
- Şifre değişikliğinde eski JWT'ler invalidate olmuyor (7 günlük token geçerli kalır)
- Geçersiz voice parametresi sessizce Emel'e fallback (voice_used response'ta yok)

## Backlog
- **P1**: Production hardening (debug_token gating, JWT rotation, voice transparency)
- **P2**: Quiz sonuçlarını PDF olarak indirme
- **P2**: Stats sayfasında zaman aralığı filtreleri (haftalık/aylık)
- **P3**: GridFS ile büyük dosya desteği
