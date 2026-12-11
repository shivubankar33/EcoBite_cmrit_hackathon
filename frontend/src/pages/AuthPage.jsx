import { useEffect, useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  Mail,
  MapPin,
  Phone,
  ShieldCheck,
  Store,
  User,
} from 'lucide-react';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import { getDashboardPathForRole, useAuth } from '../context/AuthContext';
import { confirmPasswordReset, requestPasswordReset } from '../services/authService';

const BUSINESS_TYPES = [
  { value: 'bakery', label: 'Bakery' },
  { value: 'cafe', label: 'Café & Bistro' },
  { value: 'restaurant', label: 'Restaurant' },
  { value: 'grocery', label: 'Grocery Store' },
  { value: 'supermarket', label: 'Supermarket' },
  { value: 'other', label: 'Other Food Business' },
];

const PASSWORD_CHECKS = [
  { id: 'len', label: 'At least 8 characters', test: (v) => v.length >= 8 },
  { id: 'upper', label: 'One uppercase letter', test: (v) => /[A-Z]/.test(v) },
  { id: 'lower', label: 'One lowercase letter', test: (v) => /[a-z]/.test(v) },
  { id: 'digit', label: 'One number', test: (v) => /\d/.test(v) },
];

function validateEmailFormat(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
}

function validatePhoneFormat(phone) {
  const cleaned = phone.trim();
  if (!/^\+?[0-9\s\-()]{7,20}$/.test(cleaned)) return false;
  return cleaned.replace(/\D/g, '').length >= 7;
}

export default function AuthPage({ initialMode = 'login' }) {
  const {
    isAuthenticated,
    isLoading,
    user,
    sessionNotice,
    clearSessionNotice,
    login,
    registerConsumer,
    registerProducer,
  } = useAuth();

  const navigate = useNavigate();
  const location = useLocation();

  const isAdminPortal = initialMode === 'admin-login';
  const [mode, setMode] = useState(isAdminPortal ? 'login' : initialMode);
  const [roleTab, setRoleTab] = useState('consumer');
  const [showPassword, setShowPassword] = useState(false);

  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [registerForm, setRegisterForm] = useState({
    name: '',
    email: '',
    password: '',
    confirmPassword: '',
    phone: '',
    business_name: '',
    business_type: 'bakery',
    address: '',
  });

  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [formSuccess, setFormSuccess] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [forgotStep, setForgotStep] = useState('request');
  const [forgotForm, setForgotForm] = useState({
    email: '',
    code: '',
    newPassword: '',
    confirmPassword: '',
  });
  const [devResetCode, setDevResetCode] = useState('');

  useEffect(() => {
    setMode(initialMode === 'admin-login' ? 'login' : initialMode);
  }, [initialMode]);

  if (!isLoading && isAuthenticated && user) {
    return <Navigate to={getDashboardPathForRole(user.role)} replace />;
  }

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setFieldErrors({});
    setFormError('');
    setFormSuccess('');
    setDevResetCode('');
    clearSessionNotice();
  };

  const openForgotPassword = () => {
    setMode('forgot');
    setForgotStep('request');
    setForgotForm({
      email: loginForm.email || '',
      code: '',
      newPassword: '',
      confirmPassword: '',
    });
    setFieldErrors({});
    setFormError('');
    setFormSuccess('');
    setDevResetCode('');
    clearSessionNotice();
  };

  const handleForgotRequestSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setFormSuccess('');
    setDevResetCode('');

    if (!validateEmailFormat(forgotForm.email)) {
      setFieldErrors({ email: 'Please enter a valid Gmail or email address.' });
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const res = await requestPasswordReset(forgotForm.email.trim().toLowerCase());
      setFormSuccess(res.message);
      if (res.dev_verification_code) {
        setDevResetCode(res.dev_verification_code);
      }
      setForgotStep('verify');
    } catch (err) {
      setFormError(err.message || 'Unable to send verification code. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgotResetSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setFormSuccess('');

    const errors = {};
    if (!/^\d{6}$/.test(forgotForm.code.trim())) {
      errors.code = 'Please enter the 6-digit verification code from your email.';
    }
    const failedPw = PASSWORD_CHECKS.find((check) => !check.test(forgotForm.newPassword));
    if (failedPw) {
      errors.newPassword = `Password requirement missing: ${failedPw.label.toLowerCase()}.`;
    }
    if (forgotForm.newPassword !== forgotForm.confirmPassword) {
      errors.confirmPassword = 'Passwords do not match.';
    }
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const res = await confirmPasswordReset({
        email: forgotForm.email.trim().toLowerCase(),
        code: forgotForm.code.trim(),
        new_password: forgotForm.newPassword,
      });
      setLoginForm({ email: forgotForm.email.trim().toLowerCase(), password: '' });
      setMode('login');
      setForgotStep('request');
      setDevResetCode('');
      setFormSuccess(res.message || 'Password reset successfully. Please sign in.');
    } catch (err) {
      setFormError(err.message || 'Could not verify code or reset password.');
    } finally {
      setSubmitting(false);
    }
  };

  const switchRoleTab = (nextRole) => {
    setRoleTab(nextRole);
    setFieldErrors({});
    setFormError('');
  };

  const resolvePostAuthRedirect = (authenticatedUser) => {
    const roleHome = getDashboardPathForRole(authenticatedUser.role);
    const fromPath = location.state?.from?.pathname;
    if (!fromPath || fromPath === '/auth' || fromPath === '/login' || fromPath === '/register') {
      return roleHome;
    }
    if (
      authenticatedUser.role === 'consumer' &&
      (fromPath === '/explore' || fromPath.startsWith('/consumer') || fromPath === '/profile')
    ) {
      return fromPath;
    }
    if (authenticatedUser.role === 'producer' && (fromPath.startsWith('/producer') || fromPath === '/profile')) {
      return fromPath;
    }
    if (authenticatedUser.role === 'admin' && (fromPath.startsWith('/admin') || fromPath === '/profile')) {
      return fromPath;
    }
    return roleHome;
  };

  const validateLogin = () => {
    const errors = {};
    if (!validateEmailFormat(loginForm.email)) {
      errors.email = 'Please enter a valid email address.';
    }
    if (!loginForm.password) {
      errors.password = 'Please enter your password.';
    }
    return errors;
  };

  const validateRegistration = () => {
    const errors = {};
    if (registerForm.name.trim().length < 2) {
      errors.name = 'Please enter your full name (at least 2 characters).';
    }
    if (!validateEmailFormat(registerForm.email)) {
      errors.email = 'Please enter a valid email address.';
    }
    if (!validatePhoneFormat(registerForm.phone)) {
      errors.phone = 'Please enter a valid phone number (at least 7 digits).';
    }

    const failedPw = PASSWORD_CHECKS.find((check) => !check.test(registerForm.password));
    if (failedPw) {
      errors.password = `Password requirement missing: ${failedPw.label.toLowerCase()}.`;
    }
    if (registerForm.password !== registerForm.confirmPassword) {
      errors.confirmPassword = 'Passwords do not match.';
    }

    if (roleTab === 'producer') {
      if (registerForm.business_name.trim().length < 2) {
        errors.business_name = 'Please enter your business name (at least 2 characters).';
      }
      if (!registerForm.business_type) {
        errors.business_type = 'Please select a business type.';
      }
      if (registerForm.address.trim().length < 5) {
        errors.address = 'Please enter your full business pickup address.';
      }
    }

    return errors;
  };

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    clearSessionNotice();
    setFormError('');

    const errors = validateLogin();
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const loggedInUser = await login({
        email: loginForm.email.trim(),
        password: loginForm.password,
      });
      navigate(resolvePostAuthRedirect(loggedInUser), { replace: true });
    } catch (err) {
      setFieldErrors(err.fieldErrors || {});
      setFormError(err.message || 'Unable to sign in. Please check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    clearSessionNotice();
    setFormError('');

    const errors = validateRegistration();
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      let registeredUser;
      if (roleTab === 'consumer') {
        registeredUser = await registerConsumer({
          name: registerForm.name.trim(),
          email: registerForm.email.trim(),
          password: registerForm.password,
          phone: registerForm.phone.trim(),
        });
      } else {
        registeredUser = await registerProducer({
          name: registerForm.name.trim(),
          email: registerForm.email.trim(),
          password: registerForm.password,
          phone: registerForm.phone.trim(),
          business_name: registerForm.business_name.trim(),
          business_type: registerForm.business_type,
          address: registerForm.address.trim(),
        });
      }
      navigate(getDashboardPathForRole(registeredUser.role), { replace: true });
    } catch (err) {
      setFieldErrors(err.fieldErrors || {});
      setFormError(err.message || 'Registration failed. Please review your details.');
    } finally {
      setSubmitting(false);
    }
  };

  const authNotice =
    sessionNotice ||
    (location.state?.authRequired ? 'Please sign in to access your EcoBite workspace.' : null);

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      <main className="flex-1 max-w-6xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-start">
          {/* Left Stitch Brand & Role Context Panel */}
          <aside className="lg:col-span-5 bg-light-primary text-light-on-primary rounded-xl p-gutter-xl shadow-[0_8px_28px_-6px_rgba(1,45,29,0.18)] flex flex-col gap-gutter-lg">
            <div className="inline-flex items-center gap-gutter-sm self-start px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                verified_user
              </span>
              <span>EcoBite Role Access</span>
            </div>

            <div className="flex flex-col gap-gutter-sm">
              <h1 className="font-headline text-headline-lg text-light-on-primary text-balance">
                Fresh food rescued locally, verified securely.
              </h1>
              <p className="font-body text-body-md text-light-on-primary-container">
                Sign in or create your EcoBite account to unlock nearby surplus meal deals or
                manage your store&apos;s daily rescue listings.
              </p>
            </div>

            <div className="flex flex-col gap-gutter-md pt-gutter-sm border-t border-light-on-primary/15">
              <div className="flex items-start gap-gutter-sm">
                <span className="material-symbols-outlined text-light-secondary-container text-title-lg shrink-0" aria-hidden="true">
                  shopping_bag
                </span>
                <div>
                  <h2 className="font-headline text-title-md text-light-on-primary">Consumers</h2>
                  <p className="font-body text-body-sm text-light-on-primary-container">
                    Discover nearby bakery, café, and grocery deals at 50%+ off and track your CO₂e savings.
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-gutter-sm">
                <span className="material-symbols-outlined text-light-secondary-container text-title-lg shrink-0" aria-hidden="true">
                  storefront
                </span>
                <div>
                  <h2 className="font-headline text-title-md text-light-on-primary">Food Producers</h2>
                  <p className="font-body text-body-sm text-light-on-primary-container">
                    Onboard your bakery, café, restaurant, or market to turn surplus into revenue.
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-gutter-sm rounded-lg bg-light-primary-container/80 p-gutter-md">
                <ShieldCheck className="w-5 h-5 text-light-secondary-container shrink-0 mt-0.5" aria-hidden="true" />
                <p className="font-body text-body-sm text-light-on-primary-container">
                  Administrator accounts are provisioned exclusively through EcoBite&apos;s secure
                  internal administration process and cannot be created via public sign-up.
                </p>
              </div>
            </div>
          </aside>

          {/* Right Stitch Authentication Card */}
          <section className="lg:col-span-7 bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-lg">
            {/* Mode Switcher */}
            {isAdminPortal ? (
              <div className="flex items-center justify-between gap-gutter-sm pb-gutter-xs border-b border-light-outline-variant/50">
                <div className="inline-flex items-center gap-gutter-xs px-gutter-md py-1.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md">
                  <ShieldCheck className="w-4 h-4" aria-hidden="true" />
                  <span>Admin Portal</span>
                </div>
                <Link
                  to="/auth"
                  className="font-body text-label-md text-light-primary hover:underline"
                >
                  Standard User Sign In
                </Link>
              </div>
            ) : (
              <div
                role="tablist"
                aria-label="Authentication mode"
                className="grid grid-cols-2 p-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/40"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'login'}
                  onClick={() => switchMode('login')}
                  className={`py-2.5 px-gutter-md rounded-full font-body text-label-lg transition-colors duration-state-change ${
                    mode === 'login'
                      ? 'bg-light-primary text-light-on-primary shadow-sm'
                      : 'text-light-on-surface-variant hover:text-light-primary'
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'register'}
                  onClick={() => switchMode('register')}
                  className={`py-2.5 px-gutter-md rounded-full font-body text-label-lg transition-colors duration-state-change ${
                    mode === 'register'
                      ? 'bg-light-primary text-light-on-primary shadow-sm'
                      : 'text-light-on-surface-variant hover:text-light-primary'
                  }`}
                >
                  Create Account
                </button>
              </div>
            )}

            {authNotice && (
              <div
                role="status"
                className="flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 bg-light-secondary-container/50 text-light-on-secondary-container border border-light-secondary/30 font-body text-body-sm"
              >
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{authNotice}</span>
              </div>
            )}

            {formError && (
              <div
                role="alert"
                className="flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
              >
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{formError}</span>
              </div>
            )}

            {formSuccess && (
              <div
                role="status"
                className="flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 bg-light-secondary-container/60 text-light-on-secondary-container border border-light-secondary/30 font-body text-body-sm"
              >
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{formSuccess}</span>
              </div>
            )}

            {mode === 'forgot' ? (
              forgotStep === 'request' ? (
                <form onSubmit={handleForgotRequestSubmit} noValidate className="flex flex-col gap-gutter-md">
                  <div>
                    <h2 className="font-headline text-headline-md text-light-on-surface">
                      Reset your password
                    </h2>
                    <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                      Enter your registered email address and we will send a 6-digit verification code to your Gmail inbox.
                    </p>
                  </div>

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="forgot-email" className="font-body text-label-md text-light-on-surface">
                      Email address
                    </label>
                    <div className="relative">
                      <Mail className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="forgot-email"
                        name="email"
                        type="email"
                        autoComplete="email"
                        value={forgotForm.email}
                        onChange={(e) => setForgotForm({ ...forgotForm, email: e.target.value })}
                        placeholder="you@gmail.com"
                        aria-invalid={Boolean(fieldErrors.email)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.email && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.email}</p>
                    )}
                  </div>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
                  >
                    {submitting ? 'Sending verification code…' : 'Send Verification Code'}
                  </button>

                  <button
                    type="button"
                    onClick={() => switchMode('login')}
                    className="inline-flex items-center justify-center gap-1.5 font-body text-label-md text-light-primary hover:underline"
                  >
                    <ArrowLeft className="w-4 h-4" aria-hidden="true" />
                    <span>Back to Sign In</span>
                  </button>
                </form>
              ) : (
                <form onSubmit={handleForgotResetSubmit} noValidate className="flex flex-col gap-gutter-md">
                  <div>
                    <h2 className="font-headline text-headline-md text-light-on-surface">
                      Enter verification code
                    </h2>
                    <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                      Enter the 6-digit code sent to <strong className="text-light-on-surface">{forgotForm.email}</strong> and choose a new password.
                    </p>
                  </div>

                  {devResetCode && (
                    <div className="rounded-lg px-gutter-md py-2.5 bg-light-surface-container-low border border-light-outline-variant/60 font-body text-body-sm text-light-on-surface-variant">
                      Dev SMTP Preview (configure <code className="font-mono">SMTP_USERNAME</code> &amp; <code className="font-mono">SMTP_PASSWORD</code> in <code className="font-mono">backend/.env</code> to email Gmail):{' '}
                      <strong className="font-mono text-light-primary">{devResetCode}</strong>
                    </div>
                  )}

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="forgot-code" className="font-body text-label-md text-light-on-surface">
                      6-Digit Verification Code
                    </label>
                    <div className="relative">
                      <KeyRound className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="forgot-code"
                        name="code"
                        type="text"
                        inputMode="numeric"
                        maxLength={6}
                        value={forgotForm.code}
                        onChange={(e) => setForgotForm({ ...forgotForm, code: e.target.value.replace(/\D/g, '') })}
                        placeholder="123456"
                        aria-invalid={Boolean(fieldErrors.code)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-mono text-body-md tracking-widest focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.code && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.code}</p>
                    )}
                  </div>

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="forgot-new-password" className="font-body text-label-md text-light-on-surface">
                      New Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="forgot-new-password"
                        name="newPassword"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        value={forgotForm.newPassword}
                        onChange={(e) => setForgotForm({ ...forgotForm, newPassword: e.target.value })}
                        placeholder="Create a strong new password"
                        aria-invalid={Boolean(fieldErrors.newPassword)}
                        className="w-full pl-10 pr-11 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        aria-label={showPassword ? 'Hide password' : 'Show password'}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-light-outline hover:text-light-primary"
                      >
                        {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                    {fieldErrors.newPassword && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.newPassword}</p>
                    )}
                  </div>

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="forgot-confirm-password" className="font-body text-label-md text-light-on-surface">
                      Confirm New Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="forgot-confirm-password"
                        name="confirmPassword"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        value={forgotForm.confirmPassword}
                        onChange={(e) => setForgotForm({ ...forgotForm, confirmPassword: e.target.value })}
                        placeholder="Re-enter your new password"
                        aria-invalid={Boolean(fieldErrors.confirmPassword)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.confirmPassword && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.confirmPassword}</p>
                    )}
                  </div>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
                  >
                    {submitting ? 'Resetting password…' : 'Verify Code & Reset Password'}
                  </button>

                  <div className="flex items-center justify-between text-label-md">
                    <button
                      type="button"
                      onClick={() => setForgotStep('request')}
                      className="font-body text-light-on-surface-variant hover:text-light-primary"
                    >
                      Resend code
                    </button>
                    <button
                      type="button"
                      onClick={() => switchMode('login')}
                      className="inline-flex items-center gap-1 font-body text-light-primary hover:underline"
                    >
                      <ArrowLeft className="w-4 h-4" aria-hidden="true" />
                      <span>Back to Sign In</span>
                    </button>
                  </div>
                </form>
              )
            ) : mode === 'login' ? (
              <form onSubmit={handleLoginSubmit} noValidate className="flex flex-col gap-gutter-md">
                <div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    {isAdminPortal ? 'EcoBite Admin Sign In' : 'Welcome back to EcoBite'}
                  </h2>
                  <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                    {isAdminPortal
                      ? 'Sign in with your administrator credentials to manage users, producers, listings, and platform analytics.'
                      : 'Sign in to go straight to your Consumer, Producer, or Admin dashboard.'}
                  </p>
                </div>

                <div className="flex flex-col gap-gutter-xs">
                  <label htmlFor="login-email" className="font-body text-label-md text-light-on-surface">
                    Email address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                    <input
                      id="login-email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      value={loginForm.email}
                      onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                      placeholder="you@example.com"
                      aria-invalid={Boolean(fieldErrors.email)}
                      className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                    />
                  </div>
                  {fieldErrors.email && (
                    <p className="font-body text-body-sm text-light-error">{fieldErrors.email}</p>
                  )}
                </div>

                <div className="flex flex-col gap-gutter-xs">
                  <div className="flex items-center justify-between gap-gutter-sm">
                    <label htmlFor="login-password" className="font-body text-label-md text-light-on-surface">
                      Password
                    </label>
                    <button
                      type="button"
                      onClick={openForgotPassword}
                      className="font-body text-label-md text-light-primary hover:underline"
                    >
                      Forgot password?
                    </button>
                  </div>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                    <input
                      id="login-password"
                      name="password"
                      type={showPassword ? 'text' : 'password'}
                      autoComplete="current-password"
                      value={loginForm.password}
                      onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                      placeholder="Enter your password"
                      aria-invalid={Boolean(fieldErrors.password)}
                      className="w-full pl-10 pr-11 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-light-outline hover:text-light-primary"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  {fieldErrors.password && (
                    <p className="font-body text-body-sm text-light-error">{fieldErrors.password}</p>
                  )}
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary focus-visible:ring-offset-2 transition-colors duration-state-change"
                >
                  {submitting ? 'Signing in…' : isAdminPortal ? 'Sign In to Admin Portal' : 'Sign In'}
                </button>

                {!isAdminPortal && (
                  <p className="text-center font-body text-body-sm text-light-on-surface-variant pt-1">
                    Platform administrator?{' '}
                    <Link to="/admin/login" className="text-light-primary font-medium hover:underline">
                      Sign in to Admin Portal
                    </Link>
                  </p>
                )}
              </form>
            ) : (
              <form onSubmit={handleRegisterSubmit} noValidate className="flex flex-col gap-gutter-md">
                <div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    Create your EcoBite account
                  </h2>
                  <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                    Choose whether you are rescuing meals as a Consumer or listing surplus as a Food Producer.
                  </p>
                </div>

                {/* Role Selector (Consumer or Producer only) */}
                <div className="grid grid-cols-2 gap-gutter-sm">
                  <button
                    type="button"
                    onClick={() => switchRoleTab('consumer')}
                    className={`flex items-center justify-center gap-gutter-xs py-2.5 px-gutter-md rounded-lg border font-body text-label-lg transition-colors duration-state-change ${
                      roleTab === 'consumer'
                        ? 'bg-light-secondary-container text-light-on-secondary-container border-light-secondary'
                        : 'bg-light-surface-container-low text-light-on-surface-variant border-light-outline-variant/60 hover:border-light-primary'
                    }`}
                  >
                    <User className="w-4 h-4" aria-hidden="true" />
                    <span>Consumer</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => switchRoleTab('producer')}
                    className={`flex items-center justify-center gap-gutter-xs py-2.5 px-gutter-md rounded-lg border font-body text-label-lg transition-colors duration-state-change ${
                      roleTab === 'producer'
                        ? 'bg-light-secondary-container text-light-on-secondary-container border-light-secondary'
                        : 'bg-light-surface-container-low text-light-on-surface-variant border-light-outline-variant/60 hover:border-light-primary'
                    }`}
                  >
                    <Store className="w-4 h-4" aria-hidden="true" />
                    <span>Producer</span>
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="reg-name" className="font-body text-label-md text-light-on-surface">
                      {roleTab === 'producer' ? 'Contact Name' : 'Full Name'}
                    </label>
                    <div className="relative">
                      <User className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="reg-name"
                        name="name"
                        type="text"
                        autoComplete="name"
                        value={registerForm.name}
                        onChange={(e) => setRegisterForm({ ...registerForm, name: e.target.value })}
                        placeholder="Aarav Nair"
                        aria-invalid={Boolean(fieldErrors.name)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.name && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.name}</p>
                    )}
                  </div>

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="reg-phone" className="font-body text-label-md text-light-on-surface">
                      Phone Number
                    </label>
                    <div className="relative">
                      <Phone className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="reg-phone"
                        name="phone"
                        type="tel"
                        autoComplete="tel"
                        value={registerForm.phone}
                        onChange={(e) => setRegisterForm({ ...registerForm, phone: e.target.value })}
                        placeholder="+91 9876543210"
                        aria-invalid={Boolean(fieldErrors.phone)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.phone && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.phone}</p>
                    )}
                  </div>
                </div>

                <div className="flex flex-col gap-gutter-xs">
                  <label htmlFor="reg-email" className="font-body text-label-md text-light-on-surface">
                    Email Address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                    <input
                      id="reg-email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      value={registerForm.email}
                      onChange={(e) => setRegisterForm({ ...registerForm, email: e.target.value })}
                      placeholder="you@example.com"
                      aria-invalid={Boolean(fieldErrors.email)}
                      className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                    />
                  </div>
                  {fieldErrors.email && (
                    <p className="font-body text-body-sm text-light-error">{fieldErrors.email}</p>
                  )}
                </div>

                {roleTab === 'producer' && (
                  <>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                      <div className="flex flex-col gap-gutter-xs">
                        <label htmlFor="reg-business-name" className="font-body text-label-md text-light-on-surface">
                          Business Name
                        </label>
                        <div className="relative">
                          <Store className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                          <input
                            id="reg-business-name"
                            name="business_name"
                            type="text"
                            value={registerForm.business_name}
                            onChange={(e) =>
                              setRegisterForm({ ...registerForm, business_name: e.target.value })
                            }
                            placeholder="Hearth & Grain Bakery"
                            aria-invalid={Boolean(fieldErrors.business_name)}
                            className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                          />
                        </div>
                        {fieldErrors.business_name && (
                          <p className="font-body text-body-sm text-light-error">
                            {fieldErrors.business_name}
                          </p>
                        )}
                      </div>

                      <div className="flex flex-col gap-gutter-xs">
                        <label htmlFor="reg-business-type" className="font-body text-label-md text-light-on-surface">
                          Business Type
                        </label>
                        <select
                          id="reg-business-type"
                          name="business_type"
                          value={registerForm.business_type}
                          onChange={(e) =>
                            setRegisterForm({ ...registerForm, business_type: e.target.value })
                          }
                          aria-invalid={Boolean(fieldErrors.business_type)}
                          className="w-full px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                        >
                          {BUSINESS_TYPES.map((bt) => (
                            <option key={bt.value} value={bt.value}>
                              {bt.label}
                            </option>
                          ))}
                        </select>
                        {fieldErrors.business_type && (
                          <p className="font-body text-body-sm text-light-error">
                            {fieldErrors.business_type}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-col gap-gutter-xs">
                      <label htmlFor="reg-address" className="font-body text-label-md text-light-on-surface">
                        Business Address
                      </label>
                      <div className="relative">
                        <MapPin className="w-4 h-4 text-light-outline absolute left-3.5 top-3" aria-hidden="true" />
                        <textarea
                          id="reg-address"
                          name="address"
                          rows={2}
                          value={registerForm.address}
                          onChange={(e) => setRegisterForm({ ...registerForm, address: e.target.value })}
                          placeholder="100 Feet Rd, Indiranagar, Bengaluru"
                          aria-invalid={Boolean(fieldErrors.address)}
                          className="w-full pl-10 pr-4 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                        />
                      </div>
                      {fieldErrors.address && (
                        <p className="font-body text-body-sm text-light-error">{fieldErrors.address}</p>
                      )}
                    </div>
                  </>
                )}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="reg-password" className="font-body text-label-md text-light-on-surface">
                      Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="reg-password"
                        name="password"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        value={registerForm.password}
                        onChange={(e) => setRegisterForm({ ...registerForm, password: e.target.value })}
                        placeholder="Create a strong password"
                        aria-invalid={Boolean(fieldErrors.password)}
                        className="w-full pl-10 pr-11 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        aria-label={showPassword ? 'Hide password' : 'Show password'}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-light-outline hover:text-light-primary"
                      >
                        {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                    {fieldErrors.password && (
                      <p className="font-body text-body-sm text-light-error">{fieldErrors.password}</p>
                    )}
                  </div>

                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="reg-confirm-password" className="font-body text-label-md text-light-on-surface">
                      Confirm Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-light-outline absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                      <input
                        id="reg-confirm-password"
                        name="confirmPassword"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        value={registerForm.confirmPassword}
                        onChange={(e) =>
                          setRegisterForm({ ...registerForm, confirmPassword: e.target.value })
                        }
                        placeholder="Repeat password"
                        aria-invalid={Boolean(fieldErrors.confirmPassword)}
                        className="w-full pl-10 pr-4 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                      />
                    </div>
                    {fieldErrors.confirmPassword && (
                      <p className="font-body text-body-sm text-light-error">
                        {fieldErrors.confirmPassword}
                      </p>
                    )}
                  </div>
                </div>

                {/* Live Password Strength Checklist */}
                <div className="grid grid-cols-2 gap-gutter-xs p-gutter-sm rounded-lg bg-light-surface-container-low border border-light-outline-variant/40">
                  {PASSWORD_CHECKS.map((check) => {
                    const passed = check.test(registerForm.password);
                    return (
                      <div
                        key={check.id}
                        className={`flex items-center gap-gutter-xs font-body text-body-sm ${
                          passed ? 'text-light-secondary' : 'text-light-on-surface-variant'
                        }`}
                      >
                        <CheckCircle2 className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                        <span>{check.label}</span>
                      </div>
                    );
                  })}
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary focus-visible:ring-offset-2 transition-colors duration-state-change"
                >
                  {submitting
                    ? 'Creating account…'
                    : roleTab === 'producer'
                      ? 'Register Food Business'
                      : 'Create Consumer Account'}
                </button>
              </form>
            )}
          </section>
        </div>
      </main>

      <Footer />
    </div>
  );
}
