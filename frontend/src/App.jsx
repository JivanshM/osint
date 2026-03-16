import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import Investigate from './pages/Investigate';
import Modules from './pages/Modules';
import CTFAttack from './pages/CTFAttack';
import './App.css';

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/investigate" element={<Investigate />} />
        <Route path="/ctf" element={<CTFAttack />} />
        <Route path="/modules" element={<Modules />} />
      </Routes>
    </BrowserRouter>
  );
}
