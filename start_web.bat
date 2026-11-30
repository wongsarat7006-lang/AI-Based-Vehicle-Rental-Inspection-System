@echo off
chcp 65001 >nul
cd /d %~dp0web
if not exist .env.local copy env.local.example .env.local
if not exist node_modules call npm install
npm run dev
