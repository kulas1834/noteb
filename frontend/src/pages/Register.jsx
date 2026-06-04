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

const Register = () => {
  const navigate = useNavigate();
  const { register, user, loading } = useAuth();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (loading) return null;
  if (user) return <Navigate to="/" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (password.length < 6) {
      toast.error('Şifre en az 6 karakter olmalı');
      return;
    }
    setSubmitting(true);
    try {
      await register(email, password, name);
      toast.success('Kayıt başarılı! Hoş geldiniz!');
      navigate('/');
    } catch (error) {
      toast.error(formatErr(error.response?.data?.detail) || 'Kayıt başarısız');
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
          <p className="text-[#52525B] mt-2">Yeni hesap oluşturun</p>
        </div>

        <Card className="border border-[#E4E4E7]">
          <CardHeader>
            <CardTitle style={{ fontFamily: 'Outfit, sans-serif' }}>Kayıt Ol</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-sm font-medium text-[#09090B] mb-2 block">Adınız</label>
                <Input
                  data-testid="register-name-input"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Adınız Soyadınız"
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium text-[#09090B] mb-2 block">E-posta</label>
                <Input
                  data-testid="register-email-input"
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
                  data-testid="register-password-input"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="En az 6 karakter"
                  required
                  minLength={6}
                />
              </div>
              <Button
                data-testid="register-submit-button"
                type="submit"
                disabled={submitting}
                className="w-full bg-[#002FA7] hover:bg-[#002277] text-white"
              >
                {submitting ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Kayıt olunuyor...
                  </>
                ) : (
                  'Kayıt Ol'
                )}
              </Button>
            </form>
            <p className="text-center text-sm text-[#52525B] mt-6">
              Zaten hesabınız var mı?{' '}
              <Link to="/login" data-testid="goto-login-link" className="text-[#002FA7] hover:underline font-medium">
                Giriş Yap
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Register;
