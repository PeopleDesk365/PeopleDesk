import { useEffect, useState } from 'react'
import { VStack, HStack } from '@astryxdesign/core/Layout'
import { Center } from '@astryxdesign/core/Center'
import { Text, Heading } from '@astryxdesign/core/Text'
import { Button } from '@astryxdesign/core/Button'
import { Icon } from '@astryxdesign/core/Icon'
import { rtlStyles } from '@astryxdesign/core/utils'
import { ArrowRightIcon } from '@heroicons/react/20/solid'
import { logout, me, type Me } from '../api'

// From the centered-hero template: text only (its picture is left out), centered in the viewport.
export default function Landing() {
  // undefined while checking, null when signed out.
  const [user, setUser] = useState<Me | null | undefined>(undefined)

  useEffect(() => {
    me().then(setUser)
  }, [])

  const handleLogout = async () => {
    await logout().catch(() => undefined) // signed out locally even if the server is unreachable
    setUser(null)
  }

  return (
    <Center role="main" axis="both" padding={6} minHeight="100vh">
      <VStack gap={6} hAlign="center" maxWidth={720}>
        <VStack gap={3} hAlign="center">
          <Heading level={1} type="display-2" justify="center" textWrap="balance">
            Your people. Beautifully organized.
          </Heading>
          <Text type="body" color="secondary" justify="center" textWrap="balance">
            PeopleDesk keeps your team, departments and employee records in one calm, private
            place for your organization.
          </Text>
        </VStack>

        {user === null && (
          <HStack gap={3}>
            <Button
              label="Get started"
              variant="primary"
              href="/signup"
              endContent={
                <Icon icon={ArrowRightIcon} size="sm" color="inherit" xstyle={rtlStyles.mirror} />
              }
            />
            <Button label="Log in" variant="secondary" href="/login" />
          </HStack>
        )}

        {user && (
          <VStack gap={3} hAlign="center">
            <Text type="supporting" color="secondary">
              Signed in as {user.email}
            </Text>
            <Button label="Log out" variant="secondary" onClick={handleLogout} />
          </VStack>
        )}
      </VStack>
    </Center>
  )
}
