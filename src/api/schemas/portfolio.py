from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class SocialLink(BaseModel):
    platform: str
    url: str
    icon: Optional[str] = None

class Project(BaseModel):
    title: str
    description: str
    tech_stack: List[str]
    images: List[str] = [] # URLs to images
    repo_url: Optional[str] = None
    demo_url: Optional[str] = None
    featured: bool = False

class PortfolioConfig(BaseModel):
    theme: Literal["modern", "minimal", "cyberpunk", "creative"] = "modern"
    category: Literal["developer", "designer", "marketer", "general"] = "general"
    headline: str
    bio: str
    socials: List[SocialLink] = []
    projects: List[Project] = []
    primary_color: Optional[str] = None
    
    # Generated Metadata
    seo_keywords: List[str] = []
