# NoteB - Ürün Gereksinim Dokümanı (PRD)

## Orijinal Problem Statement
PPTX ve PDF ile var olan ders notlarımı yüklediğimde bana sesli olarak anlatabilecek bir web sitesi istiyorum. Birde bu PPTX ve PDF dosyalarının içeresindeki bilgilerle bana örnek 50 (sonradan 20'ye düşürüldü) adet çoktan seçmeli sınav sorusu hazırlamış olsun. Web Sitesinin adı "NoteB" olsun.

## Kullanıcı Tercihleri
- TTS: ElevenLabs
- AI Model: GPT-4o (Emergent LLM Key ile)
- Dil: Sadece Türkçe
- Tasarım: Swiss & High-Contrast (Outfit + IBM Plex Sans, IKB Blue accent)

## Kullanıcı Personası
Eğitim materyallerini sesli dinleyerek ve test çözerek öğrenmek isteyen öğrenciler.

## Çekirdek Gereksinimler
1. PDF ve PPTX dosya yükleme
2. Dosya içeriğini sesli anlatma (ElevenLabs TTS)
3. Dosya içeriğinden çoktan seçmeli sınav soruları üretme (GPT-4o)
4. Dosyaları kategorize etme (kullanıcı tanımlı kategoriler)

## Mimari
- **Backend**: FastAPI + MongoDB + PyMuPDF (PDF) + python-pptx (PPTX) + elevenlabs (TTS) + emergentintegrations (LLM)
- **Frontend**: React + shadcn/ui + sonner toast + lucide-react
- **Tasarım**: Swiss & High-Contrast tema

## Tamamlanan Özellikler (06.2026)
- [x] Dashboard - drag-drop dosya yükleme UI
- [x] PDF/PPTX metin çıkarma
- [x] Dosya listesi ve detay sayfası
- [x] Tab tabanlı içerik / sesli anlatım / sınav görünümü
- [x] ElevenLabs entegrasyonu (audio player ile)
- [x] GPT-4o ile 20 çoktan seçmeli soru üretimi
- [x] Quiz çözme ve sonuç gösterimi
- [x] Dosya silme
- [x] **Kategori sistemi** - oluştur/sil/dosyaya ata/filtrele (kullanıcı tanımlı renk)
- [x] Sonner toast bildirimleri
- [x] ElevenLabs hata mesajı sanitization

## Bilinen Sınırlamalar
- **ElevenLabs Free Tier**: Sunucu IP'sinden free tier TTS engellenmiş (`detected_unusual_activity`). Sesli anlatım için ödemeli plan veya alternatif TTS sağlayıcısı (OpenAI TTS, Azure Speech) gerekli.

## Backlog / Sonraki Adımlar
- **P0**: TTS sağlayıcı geçişi (ElevenLabs paid plan veya OpenAI tts-1) — şu an blocker
- **P1**: Kullanıcı kimlik doğrulama (çoklu kullanıcı desteği)
- **P1**: Soru sayısını kullanıcıdan al (parametreli)
- **P2**: Quiz sonuçlarını PDF olarak indirme
- **P2**: Çalışma istatistikleri ve ilerleme takibi
- **P2**: Dosya büyük olunca progress bar
- **P2**: GridFS ile büyük dosya desteği (>16MB)
