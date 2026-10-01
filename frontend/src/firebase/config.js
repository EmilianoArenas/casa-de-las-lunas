import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

const firebaseConfig = {
  apiKey: "AIzaSyA3B38PGQfSf-xgjyvM-vDHJ36WhugyqHQ",
  authDomain: "bd-casa-de-las-lunas.firebaseapp.com",
  projectId: "bd-casa-de-las-lunas",
  storageBucket: "bd-casa-de-las-lunas.firebasestorage.app",
  messagingSenderId: "92637333799",
  appId: "1:92637333799:web:c6f2e967eb098bbb3d4102",
  measurementId: "G-D72G5JMCX8"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);