import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Loader2, BookOpen } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const ForgotPassword = () => {
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [debugToken, setDebugToken] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const response = await axios.post(`${API}/auth/forgot-password`, { email });
      toast.success('Şifre sıfırlama bağlantısı gönderildi');
      // For demo purposes, show the token
      if (response.data.debug_token) {
        setDebugToken(response.data.debug_token);
      }
    } catch (error) {
      toast.error('İşlem başarısız oldu');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-white flex items-center justify-center px-6">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-[#002FA7] rounded-lg mb-4">
            <BookOpen className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-4xl font-black text-[#002FA7]" style={{ fontFamily: 'Outfit, sans-serif' }}>
            NoteB
          </h1>
          <p className="text-[#52525B] mt-2">Şifrenizi mi unuttunuz?</p>
        </div>

        <Card className="border border-[#E4E4E7]">
          <CardHeader>
            <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Şifre Sıfırla</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-sm font-medium text-[#09090B] mb-2 block">E-posta</label>
                <Input
                  data-testid="forgot-email-input"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ornek@email.com"
                  required
                />
              </div>
              <Button
                data-testid="forgot-submit-button"
                type="submit"
                disabled={submitting}
                className="w-full bg-[#002FA7] hover:bg-[#002277] text-white"
              >
                {submitting ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    İşleniyor...
                  </>
                ) : (
                  'Sıfırlama Bağlantısı Gönder'
                )}
              </Button>
            </form>
            
            {debugToken && (
              <div className="mt-6 p-4 bg-[#FFCC00]/20 border border-[#FFCC00] rounded-md">
                <p className="text-xs font-bold text-[#09090B] mb-2">DEMO TOKEN (e-posta gönderilmediği için):</p>
                <Link 
                  to={`/reset-password?token=${debugToken}`}
                  className="text-[#002FA7] hover:underline text-sm break-all font-mono"
                  data-testid="debug-reset-link"
                >
                  /reset-password?token={debugToken.substring(0, 20)}...
                </Link>
              </div>
            )}
            
            <p className="text-center text-sm text-[#52525B] mt-6">
              <Link to="/login" data-testid="goto-login-link" className="text-[#002FA7] hover:underline font-medium">
                Giriş sayfasına dön
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default ForgotPassword;
