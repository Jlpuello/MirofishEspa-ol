import { initializeApp } from 'firebase/app';
import { getAuth, GoogleAuthProvider } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';

const firebaseConfig = {
  apiKey: "AIzaSyDhuNaTuiW-7Vd5t6xoGipuW0-s0j10kyk",
  authDomain: "mirofishunitecnar.firebaseapp.com",
  projectId: "mirofishunitecnar",
  storageBucket: "mirofishunitecnar.firebasestorage.app",
  messagingSenderId: "830405976965",
  appId: "1:830405976965:web:72d079a499f5327f8b5aec",
  measurementId: "G-5W5L7DN5E8"
};

// Dominio institucional autorizado
export const ALLOWED_DOMAIN = "@unitecnar.edu.co";

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const googleProvider = new GoogleAuthProvider();
export const db = getFirestore(app);

// Configurar Google Auth para sugerir el dominio institucional
googleProvider.setCustomParameters({
  hd: "unitecnar.edu.co"
});
