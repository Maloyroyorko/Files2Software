"""Validated native screen settings and shared, finite animation frames."""
from math import cos, sin, tau
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

STYLES = ("orbit", "pulse", "wave", "bounce", "equalizer", "progress", "ripple",
          "comet", "grid", "sweep", "steps", "heartbeat", "diamond", "shimmer", "minimal")
Style = Literal["orbit", "pulse", "wave", "bounce", "equalizer", "progress", "ripple",
                "comet", "grid", "sweep", "steps", "heartbeat", "diamond", "shimmer", "minimal"]

class ScreenDesign(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    startup: bool = True
    loading: bool = True
    farewell: bool = False
    startup_style: Style = "orbit"
    loading_style: Style = "progress"
    farewell_style: Style = "pulse"
    background: str = Field(default="#FFFFFF", pattern=r"^#[0-9A-Fa-f]{6}$")
    foreground: str = Field(default="#222222", pattern=r"^#[0-9A-Fa-f]{6}$")
    loading_text: str = Field(default="Loading…", max_length=80)
    farewell_text: str = Field(default="Thank you for visiting", max_length=80)
    social: str = Field(default="", max_length=120)
    show_logo: bool = True
    show_identifier: bool = False
    show_version: bool = True
    animate: bool = True

    @field_validator("loading_text", "farewell_text", "social")
    @classmethod
    def visible_text(cls, value):
        if value and not value.isprintable():
            raise ValueError("Screen text must be printable, single-line text")
        return value

    @model_validator(mode="after")
    def check_contrast(self):
        def luminance(code):
            channels=[int(code[i:i+2],16)/255 for i in (1,3,5)]
            linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in channels]
            return sum(c*w for c,w in zip(linear,(.2126,.7152,.0722)))
        light,dark=sorted((luminance(self.background),luminance(self.foreground)),reverse=True)
        if (light+.05)/(dark+.05)<4.5:
            raise ValueError("Screen foreground and background must have at least 4.5:1 contrast")
        return self

def frames(style: Style):
    if style not in STYLES:
        raise ValueError("Unknown animation style")
    result = []
    for step in range(24):
        t = step / 24
        a = tau * t
        shapes = []
        def dot(x, y, size, opacity=1):
            shapes.append([0, round(x-size/2, 2), round(y-size/2, 2), round(size, 2), round(size, 2), round(opacity, 2)])
        def bar(x, y, w, h, opacity=1):
            shapes.append([1, round(x, 2), round(y, 2), round(w, 2), round(h, 2), round(opacity, 2)])
        if style == "orbit":
            for i in range(8): dot(50+30*cos(a+i*tau/8), 50+30*sin(a+i*tau/8), 9, (i+1)/8)
        elif style == "pulse":
            dot(50,50,20+35*(1+sin(a))/2,.35); dot(50,50,16)
        elif style == "wave":
            for i in range(5): dot(18+i*16,50+14*sin(a+i*.9),10)
        elif style == "bounce":
            for i in range(3): dot(25+i*25,64-32*abs(sin(a+i*.6)),13)
        elif style == "equalizer":
            for i in range(5):
                h=12+45*(1+sin(a+i*1.1))/2; bar(18+i*14,50-h/2,9,h)
        elif style == "progress":
            bar(10,46,80,8,.18); bar(10,46,max(4,80*t),8)
        elif style == "ripple":
            for i in range(3):
                phase=(t+i/3)%1; dot(50,50,12+68*phase,1-phase)
        elif style == "comet":
            for i in range(5): dot(50+32*cos(a-i*.28),50+32*sin(a-i*.28),11-i,1-i*.17)
        elif style == "grid":
            for i in range(9): bar(24+(i%3)*20,24+(i//3)*20,12,12,1 if i==int(t*9) else .22)
        elif style == "sweep":
            for i in range(7): bar(10+i*12,45,8,10,max(.16,1-abs(i-t*7)*.3))
        elif style == "steps":
            for i in range(5): bar(15+i*15,69-i*10,10,10+i*10,1 if i<=int(t*5) else .22)
        elif style == "heartbeat":
            dot(50,50,16+24*max(0,sin(a*2))**3)
            for x in (18,82): bar(x-7,48,14,4,.4)
        elif style == "diamond":
            for i in range(4): dot(50+30*cos(a+i*tau/4),50+30*sin(a+i*tau/4),12,.5+i/6)
        elif style == "shimmer":
            bar(10,35,80,30,.14); bar(11+56*t,35,20,30,.95)
        else:
            for i in range(3): dot(30+i*20,50,7,1 if i==int(t*3) else .25)
        result.append(shapes)
    return result

def native_screens(project, platform):
    design = project.branding.screens
    styles = set((design.startup_style, design.loading_style, design.farewell_style))
    return {**design.model_dump(), "app_name": project.config.app_name,
            "identifier": project.config.android_package if platform == "android" else project.config.ios_bundle,
            "version": project.config.version_name,
            "frames": {style: frames(style) for style in sorted(styles)}}
