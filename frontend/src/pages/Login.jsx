import React, { useState } from 'react';
import { Link, useNavigate, Navigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Loader2, BookOpen } from 'lucide-react';
import { toast } from 'sonner';

const formatErr = (detail) => {
  if (!detail) return 'Bir hata oluştu';
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(e => e?.msg || JSON.stringify(e)).join(', ');
  return String(detail);
};

const Login = () => {
  const navigate = useNavigate();
  const { login, user, loading } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (loading) return null;
  if (user) return <Navigate to="/" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await login(email, password);
      toast.success('Giriş başarılı!');
      navigate('/');
    } catch (error) {
      toast.error(formatErr(error.response?.data?.detail) || 'Giriş başarısız');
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
          <p className="text-[#52525B] mt-2">Hesabınıza giriş yapın</p>
        </div>

        <Card className="border border-[#E4E4E7]">
          <CardHeader>
            <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Giriş Yap</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-sm font-medium text-[#09090B] mb-2 block">E-posta</label>
                <Input
                  data-testid="login-email-input"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ornek@email.com"
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium text-[#09090B] mb-2 block">Şifre</label>
                <Input
                  data-testid="login-password-input"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••"
                  required
                  minLength={6}
                />
              </div>
              <Button
                data-testid="login-submit-button"
                type="submit"
                disabled={submitting}
                className="w-full bg-[#002FA7] hover:bg-[#002277] text-white"
              >
                {submitting ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Giriş yapılıyor...
                  </>
                ) : (
                  'Giriş Yap'
                )}
              </Button>
            </form>
            <p className="text-center text-sm text-[#52525B] mt-4">
              <Link to="/forgot-password" data-testid="forgot-password-link" className="text-[#002FA7] hover:underline">
                Şifremi unuttum
              </Link>
            </p>
            <p className="text-center text-sm text-[#52525B] mt-4">
              Hesabınız yok mu?{' '}
              <Link to="/register" data-testid="goto-register-link" className="text-[#002FA7] hover:underline font-medium">
                Kayıt Ol
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Login;
