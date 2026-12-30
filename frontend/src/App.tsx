import { ViewTransition } from 'react'
import { Navigate, Route, Routes } from 'react-router'
import { AuthProvider, ProtectedRoute } from './auth/AuthProvider'
import Roles from './pages/Roles'
import Backdrop from './Backdrop'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Signup from './pages/Signup'

export default function App() {
  return (
    <>
      {/* Outside the transition, so the snow keeps falling while pages change. */}
      <Backdrop />
      {/* Router navigations run as React transitions, so every page change animates
          (the "page" class is styled in index.css). */}
      <ViewTransition default="page">
        <Routes>
          <Route element={<AuthProvider />}>
            <Route path="/" element={<Landing />} />
            <Route element={<ProtectedRoute permission="roles.list" />}>
              <Route path="/roles" element={<Roles />} />
            </Route>
          </Route>
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </ViewTransition>
    </>
  )
}
