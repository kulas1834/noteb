# NoteB - Ürün Gereksinim Dokümanı (PRD)

## Orijinal Problem Statement
PPTX ve PDF ile var olan ders notlarımı yüklediğimde bana sesli olarak anlatabilecek bir web sitesi istiyorum. Birde bu PPTX ve PDF dosyalarının içeresindeki bilgilerle bana örnek 50 (sonradan 20'ye düşürüldü, sonra parametreli 10/20/30 yapıldı) adet çoktan seçmeli sınav sorusu hazırlamış olsun. Web Sitesinin adı "NoteB" olsun.

## Kullanıcı Tercihleri ve Sonraki Talepleri
- TTS: ElevenLabs → **Google TTS (gTTS, ücretsiz)**
- AI Model: GPT-4o (Emergent LLM Key ile)
- Dil: Sadece Türkçe
- Tasarım: Swiss & High-Contrast (Outfit + IBM Plex Sans, IKB Blue accent)
- **Çoklu kullanıcı**: JWT-based authentication
- **Soru sayısı**: Parametreli (10/20/30)
- **Soru yenileme**: Regenerate endpoint
- **Kategori sürükleme**: Drag-and-drop ile dosyaları kategorilere taşıma

## Kullanıcı Personası
Eğitim materyallerini sesli dinleyerek ve test çözerek öğrenmek isteyen, dosyalarını kategorize etmek isteyen öğrenciler.

## Çekirdek Gereksinimler
1. PDF ve PPTX dosya yükleme
2. Dosya içeriğini Google TTS ile sesli anlatma (Türkçe)
3. Dosya içeriğinden 10/20/30 çoktan seçmeli sınav sorusu üretme (GPT-4o)
4. Soruları yeniden oluşturma/yenileme
5. Kullanıcı tanımlı kategoriler ile dosyaları organize etme
6. Drag-and-drop ile dosyaları kategorilere taşıma
7. Çoklu kullanıcı (her kullanıcıya özel izole depolama)

## Mimari
- **Backend**: FastAPI + MongoDB + PyMuPDF (PDF) + python-pptx (PPTX) + gTTS (Google TTS) + emergentintegrations (GPT-4o) + JWT/bcrypt
- **Frontend**: React + shadcn/ui + sonner toast + lucide-react + HTML5 native drag-and-drop
- **Auth**: JWT (7 gün), Authorization Bearer header + httpOnly cookie

## Tamamlanan Özellikler (06.2026)
- [x] **JWT Authentication**: Register, Login, Logout, /me endpoint
- [x] **User Isolation**: Tüm endpoint'ler user_id ile scope edilmiş
- [x] Dashboard - drag-drop dosya yükleme UI
- [x] PDF/PPTX metin çıkarma
- [x] Dosya listesi ve detay sayfası
- [x] Tab tabanlı içerik / sesli anlatım / sınav görünümü
- [x] **Google TTS (gTTS) entegrasyonu** - ÜCRETSİZ, Türkçe destekli
- [x] GPT-4o ile **parametreli (10/20/30) çoktan seçmeli soru** üretimi
- [x] **Quiz regenerate** endpoint ve butonu
- [x] Quiz çözme ve sonuç gösterimi
- [x] Kategori sistemi (oluştur/sil/dosyaya ata/filtrele)
- [x] **HTML5 drag-and-drop** ile dosyaları kategori sekmelerine taşıma
- [x] Sonner toast bildirimleri (bottom-right)
- [x] Dosya silme

## Test Sonuçları
- Backend: 31/31 test geçti (100%)
- Frontend: Tüm kritik akışlar çalışıyor (100%)

## Bilinen Minor Konular
- JWT stateless: Logout sonrası 7 günlük token hala geçerli (frontend localStorage temizler)
- GET /api/files N+1 sorgu (her dosya için audio/quiz find_one) — performans iyileştirmesi gerekirse $lookup ile birleştirilebilir

## Sonraki Adımlar / Backlog
- **P1**: Quiz sonuçlarını PDF olarak indirme (paylaşılabilir rapor)
- **P1**: Çalışma istatistikleri ve ilerleme takibi dashboard
- **P2**: Şifre sıfırlama akışı
- **P2**: Dosya yükleme progress bar
- **P2**: Quiz cevap geçmişi (kullanıcı son çözdüğü doğru/yanlışları görsün)
- **P2**: Kategori içinde dosya sıralaması (alfabetik / tarih)
- **P3**: GridFS ile büyük dosya desteği (>16MB)
