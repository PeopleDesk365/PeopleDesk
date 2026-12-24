import { useState } from 'react'
import { useNavigate } from 'react-router'
import { VStack } from '@astryxdesign/core/Layout'
import { Center } from '@astryxdesign/core/Center'
import { Text, Heading } from '@astryxdesign/core/Text'
import { TextInput } from '@astryxdesign/core/TextInput'
import { Button } from '@astryxdesign/core/Button'
import { Card } from '@astryxdesign/core/Card'
import { Link } from '@astryxdesign/core/Link'
import { ApiError, login, type FieldError } from '../api'


export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<FieldError[]>([])
  const [isLoading, setIsLoading] = useState(false)

  const errorFor = (field: string) => {
    const message = errors.find((error) => error.field === field)?.message
    return message ? { type: 'error' as const, message } : undefined
  }

  const handleLogin = async () => {
    setIsLoading(true)
    setErrors([])
    try {
      await login(email, password)
      navigate('/')
    } catch (error) {
      if (error instanceof ApiError && error.fields.length) {
        setErrors(error.fields)
      } else {
        // 401 and anything else: one message under the password, never which part was wrong.
        const message = error instanceof ApiError ? error.message : 'Could not reach PeopleDesk.'
        setErrors([{ field: 'password', message }])
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <Center role="main" axis="both" padding={6} minHeight="100vh">
      <VStack gap={4} hAlign="center" width="100%" maxWidth={400}>
        <Text type="body" weight="bold" size="lg">
          PeopleDesk
        </Text>

        <Card padding={8} width="100%">
          <VStack gap={4} hAlign="stretch">
            <VStack gap={1} hAlign="center">
              <Heading level={2} accessibilityLevel={1}>
                Welcome back
              </Heading>
              <Text type="body" color="secondary" size="sm">
                Log in to your organization
              </Text>
            </VStack>

            <VStack gap={2}>
              <TextInput
                label="Email"
                isLabelHidden
                type="email"
                autoComplete="email"
                placeholder="name@company.com"
                value={email}
                onChange={setEmail}
                onEnter={handleLogin}
                hasAutoFocus
                size="lg"
                status={errorFor('email')}
              />
              <TextInput
                label="Password"
                isLabelHidden
                type="password"
                autoComplete="current-password"
                placeholder="Password"
                value={password}
                onChange={setPassword}
                onEnter={handleLogin}
                size="lg"
                status={errorFor('password')}
              />
            </VStack>

            <Button
              label="Log in"
              variant="primary"
              size="lg"
              isLoading={isLoading}
              onClick={handleLogin}
            />

            <VStack hAlign="center">
              <Text type="supporting" color="secondary">
                New to PeopleDesk?{' '}
                <Link href="/signup" type="supporting">
                  Create an account
                </Link>
              </Text>
            </VStack>
          </VStack>
        </Card>
      </VStack>
    </Center>
  )
}
