"use client";

import {useEffect, useState} from "react";
import {useRouter} from "next/navigation";
import {api, readStoredSession, refreshSession, writeStoredSession} from "../lib/api";

export function saveSession(session) {
  writeStoredSession(session);
}

export function useSession() {
  const [session, setSession] = useState(null);
  const router = useRouter();

  useEffect(() => {
    const saved = readStoredSession();
    if (saved) setSession(saved);
    else router.replace("/login");

    function handleChange(event) {
      if (event.detail) setSession(event.detail);
      else setSession(null);
    }
    window.addEventListener("assistant-session-changed", handleChange);
    return () => window.removeEventListener("assistant-session-changed", handleChange);
  }, [router]);

  async function rotate() {
    const next = await refreshSession();
    if (!next) {
      writeStoredSession(null);
      router.replace("/login");
      return false;
    }
    setSession(next);
    return true;
  }

  async function logout() {
    try {
      if (session?.token) {
        await api("/users/logout", {token: session.token, method: "POST"});
      }
    } finally {
      writeStoredSession(null);
      router.replace("/login");
    }
  }

  return {session, logout, rotate};
}
