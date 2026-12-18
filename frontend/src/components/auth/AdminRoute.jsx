import PropTypes from 'prop-types'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/useAuth.js'

function AdminRoute({ children }) {
  const { isAuthenticated, role, roleStatus } = useAuth()
  const location = useLocation()

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (roleStatus === 'loading') {
    return <p role="status">Checking account access...</p>
  }

  if (roleStatus !== 'loaded' || role !== 'admin') {
    return <Navigate to="/account" replace />
  }

  return children
}

AdminRoute.propTypes = {
  children: PropTypes.node.isRequired,
}

export default AdminRoute
