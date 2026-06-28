import { Link } from 'react-router-dom'

import { Button } from '@/design-system/primitives'
import { LogoWordmark } from '@/shared/assets/logo'

export function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-background px-4 text-center">
      <LogoWordmark />
      <div>
        <p className="text-6xl font-extrabold tracking-tight text-primary">404</p>
        <h1 className="mt-2 text-xl font-semibold">Page not found</h1>
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          The page you’re looking for doesn’t exist or has moved.
        </p>
      </div>
      <Link to="/citizen">
        <Button>Back to home</Button>
      </Link>
    </div>
  )
}
