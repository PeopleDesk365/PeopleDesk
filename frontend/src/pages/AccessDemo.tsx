import { useCallback, useEffect, useRef, useState } from 'react'
import { Center } from '@astryxdesign/core/Center'
import { VStack, HStack } from '@astryxdesign/core/Layout'
import { Heading, Text } from '@astryxdesign/core/Text'
import { Button } from '@astryxdesign/core/Button'
import { protectedRequest, type Access, type Me } from '../api'

const labels = { owner: 'Owner', hr_admin: 'HR admin', employee: 'Employee' }

export default function AccessDemo() {
  const [access, setAccess] = useState<Access>()
  const [members, setMembers] = useState<Me[]>([])
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const pending = useRef(false)

  const sync = useCallback(async (target?: Me) => {
    if (pending.current) return
    pending.current = true
    setBusy(true)
    let notice = ''
    try {
      if (target) {
        try {
          const updated = await protectedRequest<Me>('/users/' + target.id + '/role', {
            role: target.role === 'employee' ? 'hr_admin' : 'employee',
          })
          notice = updated.email + ' is now ' + labels[updated.role] + '.'
        } catch (error) {
          notice = error instanceof Error ? error.message : 'Change failed.'
        }
      }
      const current = await protectedRequest<Access>('/access')
      const rows = current.permissions.includes('directory:read')
        ? await protectedRequest<Me[]>('/directory') : []
      setAccess(current)
      setMembers(rows)
      setMessage(notice)
    } catch (error) {
      setAccess(undefined)
      setMembers([])
      setMessage(error instanceof Error ? error.message : 'Unable to load access.')
    } finally {
      setBusy(false)
      pending.current = false
    }
  }, [])

  useEffect(() => {
    const check = () => void sync()
    check()
    window.addEventListener('focus', check)
    return () => window.removeEventListener('focus', check)
  }, [sync])

  return (
    <Center minHeight="100vh" padding={5}>
      <VStack gap={5} maxWidth={680}>
        <Heading level={1}>Workspace access</Heading>
        {access && <Text>{access.email} · {labels[access.role]}</Text>}
        {message && <p role="status">{message}</p>}
        {access && !access.permissions.includes('directory:read') &&
          <Text color="secondary">You can view your own account. The directory is available to HR admins and owners.</Text>}
        {members.length > 0 && <Heading level={2}>Account directory</Heading>}
        {members.map(member => (
          <VStack gap={2} key={member.id}>
            <Text>{member.email} · {labels[member.role]}</Text>
            {access?.permissions.includes('roles:write') && member.role !== 'owner' && !busy &&
              <Button variant="secondary" label={member.role === 'employee' ? 'Promote to HR admin' : 'Change to employee'}
                onClick={() => void sync(member)} />}
          </VStack>
        ))}
        <HStack gap={2}>
          {!busy && <Button label="Check access" onClick={() => void sync()} />}
          <Button href="/" variant="secondary" label="Home" />
        </HStack>
        {busy && <Text>Checking access…</Text>}
        {!access && !busy && <Button href="/login" label="Log in" />}
      </VStack>
    </Center>
  )
}
