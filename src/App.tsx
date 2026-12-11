import { Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar";
import ChangePassword from "./components/ChangePassword";
import LoginModal from "./components/LoginModal";
import WelcomeBanner from "./components/WelcomeBanner";
import EventsPage from "./pages/EventsPage";
import UsersPage from "./pages/UsersPage";
import NotFound from "./pages/NotFound";
import { useAuth } from "./useAuth";

function App() {
  const { user, loading } = useAuth();

  if (loading) return <p style={{ padding: 24 }}>Loading...</p>;
  // Signed-out visitors get the login form and nothing else. The API enforces the same.
  if (!user) return <LoginModal />;
  // A temporary password allows nothing else. The API enforces the same.
  if (user.mustChangePassword) return <ChangePassword />;

  return (
    <>
      <Navbar />
      <div className="container">
        <WelcomeBanner />
        <Routes>
          <Route path="/" element={<Navigate to="/events" replace />} />
          <Route path="/events" element={<EventsPage />} />
          <Route
            path="/users"
            element={user.role === "admin" ? <UsersPage /> : <Navigate to="/events" replace />}
          />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </div>
    </>
  );
}

export default App;
