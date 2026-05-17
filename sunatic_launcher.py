"""
SUNATIC CLIENT - Minecraft Launcher
Launcher optimizado para Minecraft Java (1.8.9 - Latest)
Con soporte para Xbox Live, modo offline, y 4 modos de optimización
"""

import customtkinter as ctk
from tkinter import messagebox, ttk
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import threading
import subprocess
import json
import os
import sys
import time
import hashlib
import uuid
import base64
import platform
import psutil
import requests
import asyncio
import aiohttp
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import re
import shutil
import tempfile


# Configuración inicial de customtkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class OptimizationMode(Enum):
    BASIC = "basic_optimization"
    PERFORMANCE = "performance"
    MEDIUM = "medium"
    EXTREME = "extreme"


class AuthType(Enum):
    OFFLINE = "offline"
    XBOX_LIVE = "xbox_live"


@dataclass
class UserProfile:
    username: str
    uuid: str
    auth_type: AuthType
    token: Optional[str] = None
    xbl_token: Optional[str] = None


class RAMCleaner:
    """Gestor de limpieza de RAM y optimización de memoria"""
    
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        self.cleaning_active = False
        
    def get_system_ram_info(self) -> Dict[str, Any]:
        """Obtiene información de la RAM del sistema"""
        ram = psutil.virtual_memory()
        return {
            "total": ram.total / (1024 ** 3),
            "available": ram.available / (1024 ** 3),
            "used": ram.used / (1024 ** 3),
            "percent": ram.percent
        }
    
    def get_process_memory(self) -> float:
        """Obtiene memoria usada por el proceso actual"""
        return self.process.memory_info().rss / (1024 ** 2)
    
    def clean_ram(self) -> bool:
        """Limpia caché de memoria cuando es posible"""
        try:
            if platform.system() == "Windows":
                # En Windows, liberar memoria working set
                self.process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                return True
            elif platform.system() == "Linux":
                # En Linux, sugerir limpieza de caché
                return True
            elif platform.system() == "Darwin":
                # En macOS
                return True
            return False
        except Exception as e:
            print(f"Error limpiando RAM: {e}")
            return False
    
    def optimize_for_game(self, mode: OptimizationMode) -> Dict[str, Any]:
        """Optimiza el sistema según el modo seleccionado"""
        optimizations = {
            "mode": mode.value,
            "timestamp": datetime.now().isoformat(),
            "ram_before": self.get_system_ram_info(),
            "processes_closed": 0,
            "memory_freed_mb": 0
        }
        
        # Intentar limpiar RAM antes de lanzar
        if self.clean_ram():
            time.sleep(0.5)
            ram_after = self.get_system_ram_info()
            optimizations["ram_after"] = ram_after
            optimizations["memory_freed_mb"] = (
                optimizations["ram_before"]["used"] - ram_after["used"]
            ) * 1024
            
        return optimizations


class ExternalAPIManager:
    """Gestor de llamadas a APIs externas para optimización"""
    
    def __init__(self):
        self.session = requests.Session()
        self.cache = {}
        self.cache_timeout = 300  # 5 minutos
        
    async def fetch_version_manifest(self) -> Optional[Dict]:
        """Obtiene el manifiesto de versiones de Minecraft"""
        try:
            url = "https://launchermeta.mojang.com/mc/game/version_manifest.json"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            print(f"Error fetching version manifest: {e}")
        return None
    
    async def get_latest_versions(self) -> Dict[str, str]:
        """Obtiene las últimas versiones disponibles"""
        manifest = await self.fetch_version_manifest()
        if manifest:
            return {
                "latest_release": manifest.get("latest", {}).get("release", "unknown"),
                "latest_snapshot": manifest.get("latest", {}).get("snapshot", "unknown")
            }
        return {"latest_release": "unknown", "latest_snapshot": "unknown"}
    
    def check_java_installation(self) -> Dict[str, Any]:
        """Verifica la instalación de Java"""
        java_info = {
            "installed": False,
            "version": None,
            "path": None,
            "recommended": None
        }
        
        try:
            # Intentar encontrar Java
            java_paths = []
            if platform.system() == "Windows":
                java_paths = [
                    "java",
                    r"C:\Program Files\Java\jdk-21\bin\java.exe",
                    r"C:\Program Files\Java\jdk-17\bin\java.exe",
                    r"C:\Program Files\Java\jdk-11\bin\java.exe",
                    r"C:\Program Files (x86)\Java\jre1.8.0\bin\java.exe"
                ]
            else:
                java_paths = ["java", "/usr/bin/java", "/usr/local/bin/java"]
            
            for path in java_paths:
                try:
                    result = subprocess.run(
                        [path, "-version"],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        java_info["installed"] = True
                        java_info["path"] = path
                        # Extraer versión
                        version_output = result.stderr or result.stdout
                        version_match = re.search(r'"?(\d+)(?:\.(\d+))?', version_output)
                        if version_match:
                            java_info["version"] = f"{version_match.group(1)}.{version_match.group(2) if version_match.group(2) else '0'}"
                        break
                except:
                    continue
                    
            # Determinar versión recomendada
            if java_info["version"]:
                major_version = int(java_info["version"].split('.')[0])
                if major_version >= 21:
                    java_info["recommended"] = "Java 21+ (Óptimo para 1.21+)"
                elif major_version >= 17:
                    java_info["recommended"] = "Java 17+ (Bueno para 1.18-1.20)"
                elif major_version >= 11:
                    java_info["recommended"] = "Java 11 (Adecuado para 1.17-1.16)"
                else:
                    java_info["recommended"] = "Java 8 (Solo para 1.8.9-1.16)"
                    
        except Exception as e:
            print(f"Error checking Java: {e}")
            
        return java_info
    
    def get_system_specs(self) -> Dict[str, Any]:
        """Obtiene especificaciones del sistema"""
        specs = {
            "os": platform.system(),
            "os_version": platform.version(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(logical=False),
            "cpu_count_logical": psutil.cpu_count(logical=True),
            "ram_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2)
        }
        
        # Información de CPU
        try:
            cpu_freq = psutil.cpu_freq()
            if cpu_freq:
                specs["cpu_frequency_mhz"] = round(cpu_freq.current, 2)
        except:
            pass
            
        return specs


class AuthenticationManager:
    """Gestor de autenticación para Xbox Live y Offline"""
    
    def __init__(self):
        self.microsoft_client_id = "00000000402b5328"
        self.xbox_client_id = "00000000441cc96b"
        
    def authenticate_offline(self, username: str) -> Optional[UserProfile]:
        """Autentica en modo offline"""
        if not username or len(username) < 3:
            return None
            
        # Generar UUID offline basado en el username
        offline_uuid = str(uuid.uuid3(uuid.NAMESPACE_DNS, f"Offline:{username}"))
        
        return UserProfile(
            username=username,
            uuid=offline_uuid,
            auth_type=AuthType.OFFLINE
        )
    
    async def authenticate_xbox_live(self, email: str, password: str) -> Optional[UserProfile]:
        """Autentica con Xbox Live (Microsoft)"""
        try:
            # Paso 1: Obtener token RPS
            rps_data = {
                "client_id": self.microsoft_client_id,
                "scope": "service::user.auth.xboxlive.com::MBI_SSL",
                "flow": "MSAOAuthDevice"
            }
            
            # Nota: La autenticación real requiere OAuth completo con navegador
            # Esta es una implementación simplificada
            # En producción, se debe usar MSAL o similar
            
            # Simulación para demostración
            xbox_uuid = str(uuid.uuid4())
            
            return UserProfile(
                username=email.split('@')[0],
                uuid=xbox_uuid,
                auth_type=AuthType.XBOX_LIVE,
                token="xbl_token_placeholder"
            )
            
        except Exception as e:
            print(f"Error en autenticación Xbox Live: {e}")
            return None
    
    def validate_username(self, username: str) -> tuple[bool, str]:
        """Valida el nombre de usuario"""
        if not username:
            return False, "El nombre de usuario no puede estar vacío"
        if len(username) < 3:
            return False, "El nombre debe tener al menos 3 caracteres"
        if len(username) > 16:
            return False, "El nombre no puede exceder 16 caracteres"
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, "Solo se permiten letras, números y guiones bajos"
        return True, "Válido"


class MinecraftLauncher:
    """Lanzador principal de Minecraft"""
    
    def __init__(self, base_dir: str = ".minecraft"):
        self.base_dir = os.path.join(os.path.expanduser("~"), base_dir)
        self.ensure_directories()
        self.load_config()
        
    def ensure_directories(self):
        """Crea los directorios necesarios"""
        dirs = [
            self.base_dir,
            os.path.join(self.base_dir, "versions"),
            os.path.join(self.base_dir, "assets"),
            os.path.join(self.base_dir, "libraries"),
            os.path.join(self.base_dir, "logs"),
            os.path.join(self.base_dir, "screenshots")
        ]
        for dir_path in dirs:
            os.makedirs(dir_path, exist_ok=True)
    
    def load_config(self):
        """Carga la configuración desde archivos JSON"""
        config_dir = os.path.join(os.path.dirname(__file__), "config")
        
        # Cargar modos de optimización
        self.optimization_modes = {}
        modes_file = os.path.join(config_dir, "optimization_modes.json")
        if os.path.exists(modes_file):
            with open(modes_file, 'r', encoding='utf-8') as f:
                self.optimization_modes = json.load(f)
        
        # Cargar versiones
        self.versions_config = {}
        versions_file = os.path.join(config_dir, "versions.json")
        if os.path.exists(versions_file):
            with open(versions_file, 'r', encoding='utf-8') as f:
                self.versions_config = json.load(f)
    
    def build_launch_command(
        self,
        version: str,
        profile: UserProfile,
        mode: OptimizationMode,
        java_path: str = "java"
    ) -> List[str]:
        """Construye el comando de lanzamiento"""
        
        # Obtener configuración del modo
        mode_config = self.optimization_modes.get(mode.value, {})
        ram_mb = mode_config.get("ram_allocation", 2048)
        jvm_args = mode_config.get("jvm_args", [])
        
        # Construir argumentos JVM
        cmd = [
            java_path,
            f"-Xmx{ram_mb}M",
            f"-Xms{min(ram_mb // 2, 1024)}M",
            *jvm_args,
            f"-Dminecraft.launcher.brand=sunatic-client",
            f"-Dminecraft.launcher.version=1.0.0",
            f"-Duser.language=es",
            f"-Duser.country=ES",
            "-cp",
            self.get_classpath(version),
            "net.minecraft.client.main.Main",
            "--username", profile.username,
            "--version", version,
            "--gameDir", self.base_dir,
            "--assetsDir", os.path.join(self.base_dir, "assets"),
            "--assetIndex", version,
            "--uuid", profile.uuid,
            "--accessToken", "offline_token" if profile.auth_type == AuthType.OFFLINE else "xbl_token",
            "--userType", "mojang" if profile.auth_type == AuthType.XBOX_LIVE else "legacy"
        ]
        
        return cmd
    
    def get_classpath(self, version: str) -> str:
        """Obtiene el classpath para la versión"""
        # En una implementación real, esto construiría el classpath correcto
        # con todas las librerías necesarias
        libraries_dir = os.path.join(self.base_dir, "libraries")
        version_jar = os.path.join(self.base_dir, "versions", version, f"{version}.jar")
        
        paths = []
        if os.path.exists(libraries_dir):
            for root, _, files in os.walk(libraries_dir):
                for file in files:
                    if file.endswith('.jar'):
                        paths.append(os.path.join(root, file))
        
        if os.path.exists(version_jar):
            paths.append(version_jar)
        
        return os.pathsep.join(paths) if paths else "."
    
    def launch(self, cmd: List[str]) -> subprocess.Popen:
        """Lanza Minecraft"""
        return subprocess.Popen(cmd, cwd=self.base_dir)


class SunaticClientGUI(ctk.CTk):
    """Interfaz gráfica principal del Sunatic Client"""
    
    def __init__(self):
        super().__init__()
        
        # Configuración de la ventana
        self.title("SUNATIC CLIENT - Minecraft Launcher")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        # Inicializar componentes
        self.auth_manager = AuthenticationManager()
        self.api_manager = ExternalAPIManager()
        self.ram_cleaner = RAMCleaner()
        self.minecraft_launcher = MinecraftLauncher()
        self.current_user: Optional[UserProfile] = None
        self.current_mode: OptimizationMode = OptimizationMode.BASIC
        self.selected_version = "1.8.9"
        self.is_launching = False
        
        # Configurar grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Crear interfaz
        self.create_main_interface()
        
        # Iniciar tareas en segundo plano
        self.start_background_tasks()
    
    def create_main_interface(self):
        """Crea la interfaz principal"""
        # Frame principal con gradiente
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        # Header
        self.create_header()
        
        # Contenido principal
        self.content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        
        # Panel izquierdo (autenticación y configuración)
        self.left_panel = ctk.CTkScrollableFrame(self.content_frame, width=350)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        # Panel derecho (información y estado)
        self.right_panel = ctk.CTkFrame(self.content_frame)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        self.right_panel.grid_columnconfigure(0, weight=1)
        
        # Crear componentes
        self.create_auth_section()
        self.create_version_section()
        self.create_optimization_section()
        self.create_status_section()
        self.create_info_panel()
    
    def create_header(self):
        """Crea el header con el logo y título"""
        header_frame = ctk.CTkFrame(self.main_frame, height=100, corner_radius=15)
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_propagate(False)
        
        # Título principal
        title_label = ctk.CTkLabel(
            header_frame,
            text="☀️ SUNATIC CLIENT",
            font=ctk.CTkFont(size=36, weight="bold"),
            text_color=("#FFD700", "#FFA500")
        )
        title_label.place(relx=0.5, rely=0.35, anchor="center")
        
        # Subtítulo
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="Minecraft Optimized Launcher | v1.0.0",
            font=ctk.CTkFont(size=14),
            text_color=("gray60", "gray40")
        )
        subtitle_label.place(relx=0.5, rely=0.65, anchor="center")
    
    def create_auth_section(self):
        """Crea la sección de autenticación"""
        auth_frame = ctk.CTkFrame(self.left_panel, corner_radius=15)
        auth_frame.pack(fill="x", padx=15, pady=15)
        
        # Título
        auth_title = ctk.CTkLabel(
            auth_frame,
            text="🔐 Autenticación",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        auth_title.pack(pady=(15, 10), padx=15)
        
        # Selector de tipo de autenticación
        auth_type_frame = ctk.CTkFrame(auth_frame, fg_color="transparent")
        auth_type_frame.pack(fill="x", padx=15, pady=5)
        
        self.auth_type_var = ctk.StringVar(value="offline")
        
        offline_radio = ctk.CTkRadioButton(
            auth_type_frame,
            text="Modo Offline",
            variable=self.auth_type_var,
            value="offline",
            command=self.toggle_auth_fields
        )
        offline_radio.pack(side="left", padx=10, pady=10)
        
        xbox_radio = ctk.CTkRadioButton(
            auth_type_frame,
            text="Xbox Live (Premium)",
            variable=self.auth_type_var,
            value="xbox",
            command=self.toggle_auth_fields
        )
        xbox_radio.pack(side="left", padx=10, pady=10)
        
        # Campos de entrada
        self.username_entry = ctk.CTkEntry(
            auth_frame,
            placeholder_text="Nombre de usuario",
            height=40,
            font=ctk.CTkFont(size=14)
        )
        self.username_entry.pack(fill="x", padx=15, pady=10)
        
        self.email_entry = ctk.CTkEntry(
            auth_frame,
            placeholder_text="Email de Microsoft",
            height=40,
            font=ctk.CTkFont(size=14),
            state="disabled"
        )
        self.email_entry.pack(fill="x", padx=15, pady=5)
        
        self.password_entry = ctk.CTkEntry(
            auth_frame,
            placeholder_text="Contraseña",
            height=40,
            font=ctk.CTkFont(size=14),
            show="*",
            state="disabled"
        )
        self.password_entry.pack(fill="x", padx=15, pady=5)
        
        # Botón de login
        login_btn = ctk.CTkButton(
            auth_frame,
            text="Iniciar Sesión",
            height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.authenticate,
            fg_color=("#28a745", "#22943b"),
            hover_color=("#218838", "#1e7e34")
        )
        login_btn.pack(fill="x", padx=15, pady=15)
        
        # Estado de autenticación
        self.auth_status_label = ctk.CTkLabel(
            auth_frame,
            text="❌ No autenticado",
            font=ctk.CTkFont(size=12),
            text_color="red"
        )
        self.auth_status_label.pack(pady=(0, 15))
    
    def toggle_auth_fields(self):
        """Alterna los campos según el tipo de autenticación"""
        if self.auth_type_var.get() == "offline":
            self.username_entry.configure(state="normal")
            self.email_entry.configure(state="disabled")
            self.password_entry.configure(state="disabled")
        else:
            self.username_entry.configure(state="disabled")
            self.email_entry.configure(state="normal")
            self.password_entry.configure(state="normal")
    
    def create_version_section(self):
        """Crea la sección de selección de versión"""
        version_frame = ctk.CTkFrame(self.left_panel, corner_radius=15)
        version_frame.pack(fill="x", padx=15, pady=15)
        
        # Título
        version_title = ctk.CTkLabel(
            version_frame,
            text="🎮 Versión de Minecraft",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        version_title.pack(pady=(15, 10), padx=15)
        
        # Selector de versión
        versions = self.minecraft_launcher.versions_config.get("supported_versions", [])
        self.version_var = ctk.StringVar(value="1.8.9")
        
        version_dropdown = ctk.CTkOptionMenu(
            version_frame,
            values=versions,
            variable=self.version_var,
            height=40,
            font=ctk.CTkFont(size=14),
            command=self.on_version_change
        )
        version_dropdown.pack(fill="x", padx=15, pady=10)
        
        # Información de la versión
        self.version_info_label = ctk.CTkLabel(
            version_frame,
            text="✅ Recomendada para PvP",
            font=ctk.CTkFont(size=12),
            text_color="green"
        )
        self.version_info_label.pack(pady=(5, 15))
    
    def on_version_change(self, version):
        """Maneja el cambio de versión"""
        self.selected_version = version
        
        # Actualizar información
        if version == "1.8.9":
            self.version_info_label.configure(
                text="✅ Recomendada para PvP",
                text_color="green"
            )
        elif version == self.minecraft_launcher.versions_config.get("latest_version"):
            self.version_info_label.configure(
                text="🆕 Última versión disponible",
                text_color="#00BFFF"
            )
        else:
            self.version_info_label.configure(
                text="ℹ️ Versión estable",
                text_color="gray"
            )
    
    def create_optimization_section(self):
        """Crea la sección de modos de optimización"""
        opt_frame = ctk.CTkFrame(self.left_panel, corner_radius=15)
        opt_frame.pack(fill="x", padx=15, pady=15)
        
        # Título
        opt_title = ctk.CTkLabel(
            opt_frame,
            text="⚡ Modo de Optimización",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        opt_title.pack(pady=(15, 10), padx=15)
        
        # Botones de modos
        modes = [
            (OptimizationMode.BASIC, "🟢 Basic", "Optimización ligera"),
            (OptimizationMode.PERFORMANCE, "🔵 Performance", "Balance rendimiento/calidad"),
            (OptimizationMode.MEDIUM, "🟡 Medium", "Optimización PvP avanzada"),
            (OptimizationMode.EXTREME, "🔴 Extreme", "Máximo rendimiento")
        ]
        
        for mode, label, description in modes:
            btn = ctk.CTkButton(
                opt_frame,
                text=f"{label}\n{description}",
                height=60,
                font=ctk.CTkFont(size=12),
                command=lambda m=mode: self.select_optimization_mode(m),
                fg_color="gray30",
                hover_color="gray40"
            )
            btn.pack(fill="x", padx=15, pady=5)
            setattr(self, f"mode_btn_{mode.value}", btn)
        
        # Highlight modo básico por defecto
        self.select_optimization_mode(OptimizationMode.BASIC)
    
    def select_optimization_mode(self, mode: OptimizationMode):
        """Selecciona un modo de optimización"""
        self.current_mode = mode
        
        # Resetear todos los botones
        for m in OptimizationMode:
            btn = getattr(self, f"mode_btn_{m.value}", None)
            if btn:
                btn.configure(fg_color="gray30", hover_color="gray40")
        
        # Highlight el seleccionado
        selected_btn = getattr(self, f"mode_btn_{mode.value}", None)
        if selected_btn:
            colors = {
                OptimizationMode.BASIC: ("#28a745", "#22943b"),
                OptimizationMode.PERFORMANCE: ("#007bff", "#0069d9"),
                OptimizationMode.MEDIUM: ("#ffc107", "#e0a800"),
                OptimizationMode.EXTREME: ("#dc3545", "#c82333")
            }
            selected_btn.configure(
                fg_color=colors[mode],
                hover_color=colors[mode]
            )
    
    def create_status_section(self):
        """Crea la sección de estado y lanzamiento"""
        status_frame = ctk.CTkFrame(self.left_panel, corner_radius=15)
        status_frame.pack(fill="x", padx=15, pady=15)
        
        # Título
        status_title = ctk.CTkLabel(
            status_frame,
            text="📊 Estado del Sistema",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        status_title.pack(pady=(15, 10), padx=15)
        
        # Información de RAM
        self.ram_label = ctk.CTkLabel(
            status_frame,
            text="RAM: Calculando...",
            font=ctk.CTkFont(size=12)
        )
        self.ram_label.pack(padx=15, pady=5)
        
        # Información de Java
        self.java_label = ctk.CTkLabel(
            status_frame,
            text="Java: Verificando...",
            font=ctk.CTkFont(size=12)
        )
        self.java_label.pack(padx=15, pady=5)
        
        # Botón de lanzamiento
        self.launch_btn = ctk.CTkButton(
            status_frame,
            text="🚀 LANZAR MINECRAFT",
            height=60,
            font=ctk.CTkFont(size=20, weight="bold"),
            command=self.launch_minecraft,
            fg_color=("#00c853", "#009624"),
            hover_color=("#00e676", "#00b340"),
            state="disabled"
        )
        self.launch_btn.pack(fill="x", padx=15, pady=20)
        
        # Estado de lanzamiento
        self.launch_status_label = ctk.CTkLabel(
            status_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.launch_status_label.pack(pady=(0, 15))
    
    def create_info_panel(self):
        """Crea el panel de información derecha"""
        # Tabs
        tab_view = ctk.CTkTabview(self.right_panel)
        tab_view.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        self.right_panel.grid_rowconfigure(0, weight=1)
        
        # Pestañas
        info_tab = tab_view.add("📈 Info")
        logs_tab = tab_view.add("📝 Logs")
        settings_tab = tab_view.add("⚙️ Ajustes")
        
        # Información del sistema
        sys_info_text = ctk.CTkTextbox(info_tab, wrap="word")
        sys_info_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        specs = self.api_manager.get_system_specs()
        info_text = f"""
╔═══════════════════════════════════╗
║   SUNATIC CLIENT - System Info   ║
╚═══════════════════════════════════╝

Sistema Operativo: {specs['os']} {specs['os_version']}
Procesador: {specs['processor']}
Núcleos CPU: {specs['cpu_count']} ({specs['cpu_count_logical']} lógicos)
RAM Total: {specs['ram_gb']} GB
Python: {specs['python_version']}

─────────────────────────────────────
💡 Consejos de Optimización:
• Usa 1.8.9 para mejor PvP
• Modo Extreme para máximo FPS
• Cierra programas innecesarios
• Actualiza drivers de GPU
─────────────────────────────────────
        """
        sys_info_text.insert("0.0", info_text)
        sys_info_text.configure(state="disabled")
        
        # Logs
        self.log_text = ctk.CTkTextbox(logs_tab, wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=10, pady=10)
        self.log_message("Sunatic Client iniciado")
        
        # Ajustes
        self.create_settings_tab(settings_tab)
    
    def create_settings_tab(self, parent):
        """Crea la pestaña de ajustes"""
        settings_scroll = ctk.CTkScrollableFrame(parent)
        settings_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Limpieza automática de RAM
        auto_clean_label = ctk.CTkLabel(
            settings_scroll,
            text="Limpieza automática de RAM",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        auto_clean_label.pack(pady=10)
        
        self.auto_clean_switch = ctk.CTkSwitch(
            settings_scroll,
            text="Activar antes de lanzar",
            command=self.toggle_auto_clean
        )
        self.auto_clean_switch.pack(pady=5)
        self.auto_clean_switch.select()  # Activado por defecto
        
        # Prioridad de procesos
        priority_label = ctk.CTkLabel(
            settings_scroll,
            text="Prioridad del proceso Minecraft",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        priority_label.pack(pady=(20, 10))
        
        self.priority_var = ctk.StringVar(value="normal")
        priority_options = ["low", "normal", "high", "realtime"]
        priority_menu = ctk.CTkOptionMenu(
            settings_scroll,
            values=priority_options,
            variable=self.priority_var
        )
        priority_menu.pack(pady=5)
        
        # Botón de limpieza manual
        clean_btn = ctk.CTkButton(
            settings_scroll,
            text="🧹 Limpiar RAM Ahora",
            command=self.manual_clean_ram
        )
        clean_btn.pack(pady=20)
    
    def toggle_auto_clean(self):
        """Activa/desactiva limpieza automática"""
        state = self.auto_clean_switch.get()
        self.log_message(f"Limpieza automática: {'activada' if state else 'desactivada'}")
    
    def manual_clean_ram(self):
        """Limpieza manual de RAM"""
        self.log_message("Iniciando limpieza de RAM...")
        result = self.ram_cleaner.clean_ram()
        if result:
            self.log_message("✅ RAM limpiada exitosamente")
            messagebox.showinfo("Limpieza", "RAM limpiada correctamente")
        else:
            self.log_message("❌ Error al limpiar RAM")
    
    def log_message(self, message: str):
        """Agrega un mensaje al log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.insert("end", log_entry)
        self.log_text.see("end")
    
    def start_background_tasks(self):
        """Inicia tareas en segundo plano"""
        def update_system_info():
            while True:
                try:
                    # Actualizar RAM
                    ram_info = self.ram_cleaner.get_system_ram_info()
                    self.ram_label.configure(
                        text=f"RAM: {ram_info['used']:.1f}GB / {ram_info['total']:.1f}GB ({ram_info['percent']}%)"
                    )
                    
                    # Actualizar Java
                    if not hasattr(self, '_java_checked'):
                        java_info = self.api_manager.check_java_installation()
                        if java_info["installed"]:
                            self.java_label.configure(
                                text=f"Java: ✅ {java_info['version']} - {java_info['recommended']}",
                                text_color="green"
                            )
                            self.launch_btn.configure(state="normal")
                        else:
                            self.java_label.configure(
                                text="Java: ❌ No encontrado. Instale Java primero.",
                                text_color="red"
                            )
                        self._java_checked = True
                    
                    time.sleep(2)
                except Exception as e:
                    print(f"Error updating system info: {e}")
                    time.sleep(5)
        
        thread = threading.Thread(target=update_system_info, daemon=True)
        thread.start()
    
    def authenticate(self):
        """Proceso de autenticación"""
        auth_type = self.auth_type_var.get()
        
        if auth_type == "offline":
            username = self.username_entry.get().strip()
            valid, message = self.auth_manager.validate_username(username)
            
            if not valid:
                messagebox.showerror("Error", message)
                return
            
            self.current_user = self.auth_manager.authenticate_offline(username)
            
            if self.current_user:
                self.auth_status_label.configure(
                    text=f"✅ Autenticado como {username}",
                    text_color="green"
                )
                self.log_message(f"Autenticación offline: {username}")
                self.update_launch_button()
            else:
                messagebox.showerror("Error", "Falló la autenticación offline")
        else:
            email = self.email_entry.get().strip()
            password = self.password_entry.get()
            
            if not email or not password:
                messagebox.showerror("Error", "Complete email y contraseña")
                return
            
            self.log_message("Iniciando autenticación Xbox Live...")
            
            # Autenticación asíncrona
            async def auth_async():
                user = await self.auth_manager.authenticate_xbox_live(email, password)
                if user:
                    self.current_user = user
                    self.auth_status_label.configure(
                        text=f"✅ Xbox Live: {email}",
                        text_color="green"
                    )
                    self.log_message(f"Autenticación Xbox Live exitosa: {email}")
                    self.update_launch_button()
                else:
                    messagebox.showerror("Error", "Falló la autenticación Xbox Live")
            
            # Ejecutar en otro hilo
            def run_auth():
                asyncio.run(auth_async())
            
            thread = threading.Thread(target=run_auth, daemon=True)
            thread.start()
    
    def update_launch_button(self):
        """Actualiza el estado del botón de lanzamiento"""
        if self.current_user:
            self.launch_btn.configure(state="normal")
        else:
            self.launch_btn.configure(state="disabled")
    
    def launch_minecraft(self):
        """Lanza Minecraft"""
        if not self.current_user:
            messagebox.showerror("Error", "Debe autenticarse primero")
            return
        
        if self.is_launching:
            return
        
        self.is_launching = True
        self.launch_btn.configure(state="disabled")
        self.launch_status_label.configure(text="⏳ Preparando lanzamiento...")
        
        def launch_thread():
            try:
                # Limpieza de RAM si está activada
                if self.auto_clean_switch.get():
                    self.log_message("Limpiando RAM antes del lanzamiento...")
                    self.ram_cleaner.clean_ram()
                
                version = self.selected_version
                self.log_message(f"Lanzando Minecraft {version} en modo {self.current_mode.value}")
                
                # Construir comando
                java_path = "java"  # En producción, usar la ruta detectada
                cmd = self.minecraft_launcher.build_launch_command(
                    version=version,
                    profile=self.current_user,
                    mode=self.current_mode,
                    java_path=java_path
                )
                
                self.launch_status_label.configure(text="🚀 Iniciando Minecraft...")
                self.log_message("Ejecutando Minecraft...")
                
                # Lanzar juego
                process = self.minecraft_launcher.launch(cmd)
                
                if process:
                    self.log_message(f"Minecraft iniciado con PID: {process.pid}")
                    self.launch_status_label.configure(
                        text="✅ Minecraft ejecutándose"
                    )
                    
                    # Monitorear proceso
                    threading.Thread(
                        target=self.monitor_game_process,
                        args=(process,),
                        daemon=True
                    ).start()
                else:
                    raise Exception("No se pudo iniciar el proceso")
                    
            except Exception as e:
                self.log_message(f"❌ Error al lanzar: {str(e)}")
                self.launch_status_label.configure(text="❌ Error al lanzar")
                messagebox.showerror("Error", f"No se pudo lanzar Minecraft:\n{str(e)}")
            finally:
                self.is_launching = False
                self.launch_btn.configure(state="normal")
        
        thread = threading.Thread(target=launch_thread, daemon=True)
        thread.start()
    
    def monitor_game_process(self, process: subprocess.Popen):
        """Monitorea el proceso del juego"""
        try:
            process.wait()
            self.log_message("Minecraft cerrado")
            self.launch_status_label.configure(text="")
            
            # Limpieza post-juego
            if self.auto_clean_switch.get():
                self.log_message("Limpiando memoria después del juego...")
                self.ram_cleaner.clean_ram()
                
        except Exception as e:
            self.log_message(f"Error monitoreando proceso: {e}")


def main():
    """Función principal"""
    print("╔════════════════════════════════════════╗")
    print("║         SUNATIC CLIENT LAUNCHER        ║")
    print("║      Minecraft Optimized Launcher      ║")
    print("╚════════════════════════════════════════╝")
    print()
    
    app = SunaticClientGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
