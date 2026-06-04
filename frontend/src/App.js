import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Dashboard from '@/pages/Dashboard';
import FileDetail from '@/pages/FileDetail';
import '@/App.css';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/file/:fileId" element={<FileDetail />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;