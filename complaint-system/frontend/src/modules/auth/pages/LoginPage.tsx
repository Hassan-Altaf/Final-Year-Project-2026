import { LogIn, Lock, Mail, ShieldCheck } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
} from '@/design-system/primitives'
import { login, verifyMfa } from '@/shared/api/auth'
import { ApiError } from '@/shared/api/types'
import { LogoWordmark } from '@/shared/assets/logo'
import { useAuthStore } from '@/shared/store/authStore'
import { homeForRole, type UserRole } from '@/shared/types'

interface LocationState {
  from?: string
}

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { isAuthenticated, user } = useAuthStore()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [mfaToken, setMfaToken] = useState<string | null>(null)
  const [mfaCode, setMfaCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const from = (location.state as LocationState | null)?.from

  useEffect(() => {
    if (isAuthenticated && user) navigate(from ?? homeForRole(user.role), { replace: true })
  }, [isAuthenticated, user, from, navigate])

  const finish = (role: UserRole) => {
    navigate(from ?? homeForRole(role), { replace: true })
  }

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const result = await login(email.trim(), password)
      if (result.kind === 'mfa') {
        setMfaToken(result.challenge.mfa_token)
        return
      }
      finish(result.user.role)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to sign in. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const onMfaSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!mfaToken) return
    setError(null)
    setSubmitting(true)
    try {
      const signedIn = await verifyMfa(mfaToken, mfaCode.trim())
      finish(signedIn.role)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Invalid authentication code.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-b from-accent/40 to-background px-4">
      <div className="w-full max-w-md">
        <div className="mb-6 flex justify-center">
          <LogoWordmark subtitle="Authority &amp; Admin sign in" />
        </div>
        <Card>
          <CardHeader>
            <CardTitle>{mfaToken ? 'Two-factor authentication' : 'Sign in'}</CardTitle>
            <CardDescription>
              {mfaToken
                ? 'Enter the 6-digit code from your authenticator app.'
                : 'For authority officers and administrators. Citizens don’t need an account.'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {mfaToken ? (
              <form onSubmit={onMfaSubmit} className="space-y-4" noValidate>
                <Input
                  label="Authentication code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  required
                  value={mfaCode}
                  onChange={(e) => setMfaCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  leftIcon={<ShieldCheck className="h-4 w-4" />}
                  placeholder="000000"
                />
                {error && (
                  <div role="alert" className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
                    {error}
                  </div>
                )}
                <Button type="submit" fullWidth loading={submitting} disabled={mfaCode.length !== 6}>
                  Verify &amp; sign in
                </Button>
                <Button type="button" variant="ghost" fullWidth onClick={() => { setMfaToken(null); setMfaCode('') }}>
                  Back
                </Button>
              </form>
            ) : (
              <form onSubmit={onSubmit} className="space-y-4" noValidate>
                <Input
                  label="Email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  leftIcon={<Mail className="h-4 w-4" />}
                  placeholder="you@organization.gov"
                />
                <Input
                  label="Password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  leftIcon={<Lock className="h-4 w-4" />}
                  placeholder="••••••••"
                />
                <div className="text-right">
                  <Link to="/forgot-password" className="text-xs font-medium text-primary hover:underline">
                    Forgot password?
                  </Link>
                </div>
                {error && (
                  <div role="alert" className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
                    {error}
                  </div>
                )}
                <Button
                  type="submit"
                  fullWidth
                  loading={submitting}
                  leftIcon={!submitting ? <LogIn className="h-4 w-4" /> : undefined}
                  disabled={!email || !password}
                >
                  Sign in
                </Button>
              </form>
            )}

            {!mfaToken && (
              <div className="mt-5 rounded-md bg-muted/60 p-3 text-xs text-muted-foreground">
                <p className="font-medium text-foreground">Demo credentials (seeded)</p>
                <p className="mt-1">Admin: admin@cms.gov.pk / Admin@12345</p>
                <p>Officer: officer.lesco@cms.gov.pk / Officer@12345</p>
              </div>
            )}
          </CardContent>
        </Card>
        <p className="mt-4 text-center text-sm text-muted-foreground">
          <Link to="/citizen" className="font-medium text-primary hover:underline">
            ← Back to the citizen portal
          </Link>
        </p>
      </div>
    </div>
  )
}
