import { useCallback, useEffect, useRef, useState } from 'react'
import { Navigate, Outlet } from 'react-router'
import { Center } from '@astryxdesign/core/Center'
import { VStack } from '@astryxdesign/core/Layout'
import { Button } from '@astryxdesign/core/Button'
import { Text } from '@astryxdesign/core/Text'
import { ApiError, logout, me, type Me, type Permission } from '../api'

import { AuthContext, useAuth, usePermission } from './useAuth'

// Login and signup sit outside this layout. Entering it after either loads the new account.
export function AuthProvider() {
  const [user, setUser] = useState<Me | null>()
  const [failed, setFailed] = useState(false)
  const version = useRef(0)

  const reload = useCallback(async () => {
    const current = ++version.current
    try {
      const profile = await me()
      if (current !== version.current) return
      setFailed(false)
      setUser(profile)
    } catch (error) {
      if (current !== version.current) return
      setUser(null)
      setFailed(!(error instanceof ApiError && error.status === 401))
    }
  }, [])

  useEffect(() => {
    let mounted = true
    queueMicrotask(() => { if (mounted) void reload() })
    window.addEventListener('focus', reload)
    return () => {
      mounted = false
      window.removeEventListener('focus', reload)
    }
  }, [reload])

  function signOut() {
    version.current++
    setUser(null)
    void logout().catch(() => undefined)
  }

  if (failed || user === undefined) {
    return (
      <Center axis="both" minHeight="100vh">
        <VStack gap={3} hAlign="center">
          <Text>{failed ? 'Could not check your access.' : 'Checking access…'}</Text>
          {failed && <Button label="Try again" onClick={reload} />}
        </VStack>
      </Center>
    )
  }

  return (
    <AuthContext.Provider value={{ user, reload, signOut }}>
      <Outlet />
    </AuthContext.Provider>
  )
}

export function ProtectedRoute({ permission }: { permission: Permission }) {
  const { user } = useAuth()
  const allowed = usePermission(permission)
  if (!user) return <Navigate to="/login" replace />
  if (!allowed) return <Navigate to="/" replace />
  return <Outlet key={user.id + user.role} />
}
