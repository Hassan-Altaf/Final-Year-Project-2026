import { Mail } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from '@/design-system/primitives'
import { forgotPassword } from '@/shared/api/auth'
import { ApiError } from '@/shared/api/types'
import { LogoWordmark } from '@/shared/assets/logo'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setMessage(null)
    setSubmitting(true)
    try {
      const msg = await forgotPassword(email.trim())
      setMessage(msg)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not send reset link.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-b from-accent/40 to-background px-4">
      <div className="w-full max-w-md">
        <div className="mb-6 flex justify-center">
          <LogoWordmark subtitle="Password recovery" />
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Forgot password</CardTitle>
            <CardDescription>Enter your work email. If an account exists, we will send reset instructions.</CardDescription>
          </CardHeader>
          <CardContent>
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
              {error && (
                <div role="alert" className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
                  {error}
                </div>
              )}
              {message && (
                <div role="status" className="rounded-md border border-success/30 bg-success/10 px-3 py-2 text-sm text-success">
                  {message}
                </div>
              )}
              <Button type="submit" fullWidth loading={submitting} disabled={!email.trim()}>
                Send reset link
              </Button>
            </form>
            <p className="mt-4 text-center text-sm text-muted-foreground">
              <Link to="/login" className="font-medium text-primary hover:underline">Back to sign in</Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
