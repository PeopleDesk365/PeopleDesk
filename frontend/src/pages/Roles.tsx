import { useEffect, useState } from 'react'
import { Center } from '@astryxdesign/core/Center'
import { VStack } from '@astryxdesign/core/Layout'
import { Card } from '@astryxdesign/core/Card'
import { Heading, Text } from '@astryxdesign/core/Text'
import { Button } from '@astryxdesign/core/Button'
import { ApiError, listRoles, type AssignableRole } from '../api'
import { useAuth } from '../auth/useAuth'

const labels = { employee: 'Employee', hr_admin: 'HR admin' }

export default function Roles() {
  const { user, reload } = useAuth()
  const [roles, setRoles] = useState<AssignableRole[] | null>()
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    listRoles().then(
      (rows) => { if (active) setRoles(rows) },
      (error) => {
        if (!active) return
        setRoles(null)
        if (error instanceof ApiError && [401, 403].includes(error.status)) reload()
      },
    )
    return () => { active = false }
  }, [user?.id, user?.role, reload, attempt])

  return (
    <Center role="main" axis="both" padding={6} minHeight="100vh">
      <VStack gap={4} width="100%" maxWidth={440} hAlign="stretch">
        <Heading level={1}>Assignable roles</Heading>
        <Text color="secondary">When creating a user, you can assign these roles.</Text>
        <Card padding={6} width="100%">
          <VStack gap={3} hAlign="stretch">
            {roles === undefined && <Text>Loading roles…</Text>}
            {roles === null && (
              <>
                <Text>Could not load roles.</Text>
                <Button label="Try again" onClick={() => { setRoles(undefined); setAttempt(attempt + 1) }} />
              </>
            )}
            {roles?.length === 0 && <Text>No roles available.</Text>}
            {roles?.map((role) => <Text key={role.id}>{labels[role.name]}</Text>)}
          </VStack>
        </Card>
        <Button label="Back to home" href="/" variant="secondary" />
      </VStack>
    </Center>
  )
}
