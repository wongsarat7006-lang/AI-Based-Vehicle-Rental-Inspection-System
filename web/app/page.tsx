"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { getUser } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  useEffect(() => {
    const u = getUser();
    router.replace(!u ? "/login" : u.role === "admin" ? "/admin" : "/staff");
  }, [router]);
  return null;
}
