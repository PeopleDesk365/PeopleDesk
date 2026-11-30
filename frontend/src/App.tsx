import { useEffect, useState } from 'react'
import { Center } from '@astryxdesign/core/Center'
import { Heading } from '@astryxdesign/core/Heading'
import { HStack } from '@astryxdesign/core/HStack'
import { StatusDot } from '@astryxdesign/core/StatusDot'
import { Text } from '@astryxdesign/core/Text'
import { VStack } from '@astryxdesign/core/VStack'

type ApiStatus = 'checking' | 'ok' | 'down'

const STATUS = {
  checking: { variant: 'neutral', label: 'Checking API…' },
  ok: { variant: 'success', label: 'API and database are up' },
  down: { variant: 'error', label: 'API or database unreachable' },
} as const

export default function App() {
  const [status, setStatus] = useState<ApiStatus>('checking')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => setStatus(res.ok ? 'ok' : 'down'))
      .catch(() => setStatus('down'))
  }, [])

  const { variant, label } = STATUS[status]

  return (
    <Center minHeight="100vh" padding={4}>
      <VStack gap={2} hAlign="center">
        <Heading level={1}>PeopleDesk</Heading>
        <Text color="secondary">HR portal</Text>
        <HStack gap={1} vAlign="center">
          <StatusDot variant={variant} label={label} />
          <Text type="supporting">{label}</Text>
        </HStack>
      </VStack>
    </Center>
  )
}
