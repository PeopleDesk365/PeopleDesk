import { useState } from 'react'
import { useNavigate } from 'react-router'
import { VStack } from '@astryxdesign/core/Layout'
import { Center } from '@astryxdesign/core/Center'
import { Text, Heading } from '@astryxdesign/core/Text'
import { TextInput } from '@astryxdesign/core/TextInput'
import { Button } from '@astryxdesign/core/Button'
import { Card } from '@astryxdesign/core/Card'
import { Link } from '@astryxdesign/core/Link'
import { ApiError, login, signup, type FieldError } from '../api'


export default function Signup() {
  const navigate = useNavigate()
  const [orgName, setOrgName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<FieldError[]>([])
  const [isLoading, setIsLoading] = useState(false)

  const errorFor = (field: string) => {
    const message = errors.find((error) => error.field === field)?.message
    return message ? { type: 'error' as const, message } : undefined
  }

  const handleSignup = async () => {
    setIsLoading(true)
    setErrors([])
    try {
      await signup(orgName, email, password)
      // Signed straight in with the same details: no second form to fill in.
      await login(email, password)
      navigate('/')
    } catch (error) {
      if (error instanceof ApiError && error.fields.length) {
        setErrors(error.fields)
      } else if (error instanceof ApiError && error.status === 409) {
        setErrors([{ field: 'email', message: error.message }])
      } else {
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
                Create your account
              </Heading>
              <Text type="body" color="secondary" size="sm">
                Set up PeopleDesk for your organization
              </Text>
            </VStack>

            <VStack gap={2}>
              <TextInput
                label="Organization name"
                isLabelHidden
                autoComplete="organization"
                placeholder="Organization name"
                value={orgName}
                onChange={setOrgName}
                onEnter={handleSignup}
                hasAutoFocus
                size="lg"
                status={errorFor('org_name')}
              />
              <TextInput
                label="Email"
                isLabelHidden
                type="email"
                autoComplete="email"
                placeholder="name@company.com"
                value={email}
                onChange={setEmail}
                onEnter={handleSignup}
                size="lg"
                status={errorFor('email')}
              />
              <TextInput
                label="Password"
                isLabelHidden
                type="password"
                autoComplete="new-password"
                placeholder="Password (at least 8 characters)"
                value={password}
                onChange={setPassword}
                onEnter={handleSignup}
                size="lg"
                status={errorFor('password')}
              />
            </VStack>

            <Button
              label="Create account"
              variant="primary"
              size="lg"
              isLoading={isLoading}
              onClick={handleSignup}
            />

            <VStack hAlign="center">
              <Text type="supporting" color="secondary">
                Already have an account?{' '}
                <Link href="/login" type="supporting">
                  Log in
                </Link>
              </Text>
            </VStack>
          </VStack>
        </Card>
      </VStack>
    </Center>
  )
}
