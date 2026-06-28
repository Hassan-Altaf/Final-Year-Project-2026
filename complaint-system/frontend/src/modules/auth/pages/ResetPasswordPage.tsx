import { Lock } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'

import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from '@/design-system/primitives'
import { resetPassword } from '@/shared/api/auth'
import { ApiError } from '@/shared/api/types'
import { LogoWordmark } from '@/shared/assets/logo'

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setMessage(null)
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    if (!token) {
      setError('Reset token is missing. Open the link from your email.')
      return
    }
    setSubmitting(true)
    try {
      const msg = await resetPassword(token, password)
      setMessage(msg)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not reset password.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-b from-accent/40 to-background px-4">
      <div className="w-full max-w-md">
        <div className="mb-6 flex justify-center">
          <LogoWordmark subtitle="Set a new password" />
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Reset password</CardTitle>
            <CardDescription>Choose a strong password with at least 8 characters.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onSubmit} className="space-y-4" noValidate>
              <Input
                label="New password"
                type="password"
                autoComplete="new-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                leftIcon={<Lock className="h-4 w-4" />}
              />
              <Input
                label="Confirm password"
                type="password"
                autoComplete="new-password"
                required
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                leftIcon={<Lock className="h-4 w-4" />}
              />
              {error && (
                <div role="alert" className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
                  {error}
                </div>
              )}
              {message && (
                <div role="status" className="rounded-md border border-success/30 bg-success/10 px-3 py-2 text-sm text-success">
                  {message}{' '}
                  <Link to="/login" className="font-medium underline">Sign in</Link>
                </div>
              )}
              <Button type="submit" fullWidth loading={submitting} disabled={!password || !confirm}>
                Update password
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
