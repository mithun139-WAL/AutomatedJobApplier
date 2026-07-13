"""
app/ai/hiring_agent/

Ported logic from interviewstreet/hiring-agent.
Provides resume evaluation with category-based scoring (open_source,
self_projects, production, technical_skills) + bonus/deductions.

Providers: uses the existing GroqProvider / NvidiaNIMProvider — no Ollama.
"""
