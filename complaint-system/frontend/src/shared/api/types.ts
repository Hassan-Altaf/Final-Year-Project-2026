/** Normalized error thrown by the API client for any failed request. */
export class ApiError extends Error {
  /** HTTP status (0 when the request never reached the server). */
  readonly status: number
  /** Machine-readable code from the gateway envelope, or a synthetic one. */
  readonly code: string
  /** Optional structured details (e.g. field validation errors). */
  readonly details?: unknown
  /** Correlation id echoed by the gateway, for log tracing. */
  readonly requestId?: string | null

  constructor(params: {
    status: number
    code: string
    message: string
    details?: unknown
    requestId?: string | null
  }) {
    super(params.message)
    this.name = 'ApiError'
    this.status = params.status
    this.code = params.code
    this.details = params.details
    this.requestId = params.requestId
  }

  get isNetworkError(): boolean {
    return this.status === 0
  }
}
