from collections import deque
from pynput import mouse, keyboard
import dearpygui.dearpygui as dpg
import time
import simpleaudio as sa
# import keyboard
import sys
import win32gui
import win32con

# ---------------------------------
# --- Main starting parameters  ---
# ---------------------------------
# START_POINT = [0, 0]
# END_POINT = [700, 700]
# START_POINT = [781, 357]
# END_POINT = [1129, 435]
START_POINT = [644, 0]
END_POINT = [1276, 44]
CANVAS_WIDTH = END_POINT[0] - START_POINT[0]
CANVAS_HEIGHT = END_POINT[1] - START_POINT[1]
# BAR_COLOR = [0, 255, 255, 255] #light blue
BAR_COLOR = [255, 255, 0, 255] #yellow
OUTLINE_WIDTH = 0

TARGET_FPS = 15
ANIMATION_DURATION = 30

ALPHA_CHANNEL = 165 # 0 to 255

# -------------------
# --- My Classes  ---
# -------------------
# class ProductionBar:
#     pass
# class ComboBox:
#     def __init__(self):
#         self.build_timers_queue
#         self.progress_bar_pos
#         self.building_icon_pos
        

# class Building:
#     def __init__(self):
#         self.buildTime
#         self.building_name
#         self.texture
#         self.hotkey_sequence

#     def read_build_time():
#         pass

class ProgressBar:

    def __init__(self, color, max_height, max_width, outline_width):
        self.color = color
        self.max_height = max_height
        self.max_width = max_width
        self.outline_width = outline_width
        self.current_width = 0

    def get_x_pmin(self):
        return self.outline_width # offset equals outline
    def get_y_pmin(self):
        return self.outline_width # offset equals outline
    
    def get_x_pmax(self):
        return self.max_width - self.outline_width
    def get_y_pmax(self):
        return self.max_height - self.outline_width + 1
    
    def get_color(self):
        return self.color
    def get_outline(self):
        return self.outline_width
    
    def update_color(self, new_color):
        self.color = new_color
        dpg.configure_item(
            dpg_bar,            
            color=self.get_color(),
            fill=self.get_color() 
            )
        
    def update_size(self, new_max_height = None, new_max_width = None, new_outline_width = None):
        if new_max_height is not None:
            self.height = new_max_height
        if new_max_width is not None:
            self.max_width = new_max_width
        if new_outline_width is not None:
            self.outline_width = new_outline_width

        dpg.configure_item(
            dpg_bar, 
            pmin=(self.get_x_pmin(), self.get_y_pmin()),
            pmax=(self.get_x_pmax(), self.get_y_pmax())
            )

    def animation_tick(self, fill_percent):
        self.current_width = fill_percent * self.get_x_pmax()
        dpg.configure_item(
            dpg_bar,
            pmin=( self.get_x_pmin(), self.get_y_pmin() ),
            pmax=( self.current_width, self.get_y_pmax() ) 
            )

    def animation_end(self):
        wave_obj.play()
        dpg.hide_item(dpg_bar)

    def animation_start(self):
        dpg.show_item(dpg_bar)
        self.animation_tick(0) 

class AnimationManager:
    def __init__(self, progress_bar_handler: "ProgressBar", target_fps, animation_duration):
        self.is_animating = False
        self.progress_bar_handler = progress_bar_handler
        self.target_fps = target_fps
        self.target_frame_time = 1.0 / target_fps
        self.animation_duration = animation_duration
        self.animation_start_time = 0
    
    def end_animation(self):
        self.is_animating = False
        self.progress_bar_handler.animation_end()

    def trigger_event(self):
        self.is_animating = True
        self.animation_start_time = time.time()
        self.progress_bar_handler.animation_start()        

    def animate(self, dt):
        if self.is_animating:
            elapsed = time.time() - self.animation_start_time
            fill_percent = min(elapsed / self.animation_duration, 1.0)
            self.progress_bar_handler.animation_tick(fill_percent)
        
            if fill_percent >= 1.0:
                self.end_animation()
                # print("Animacja zakończona")

class AlphaManager:
    def __init__(self, alpha_channel_value):
        self.alpha_channel_value = alpha_channel_value

    def get_alpha_channel_value(self):
        return self.alpha_channel_value

    def overwrite_alpha_channel_value(self, new_alpha_channel_value):
        self.alpha_channel_value = new_alpha_channel_value
        win32gui.SetLayeredWindowAttributes(hwnd, 0, self.alpha_channel_value, win32con.LWA_ALPHA)

    def update_alpha_channel_value(self, new_alpha_channel_value):
        self.alpha_channel_value += new_alpha_channel_value
        if self.alpha_channel_value < 0:
            self.alpha_channel_value = 0
        if self.alpha_channel_value > 255:
            self.alpha_channel_value = 255
        print("current alpha", self.alpha_channel_value)
        win32gui.SetLayeredWindowAttributes(hwnd, 0, self.alpha_channel_value, win32con.LWA_ALPHA)

class ViewPortManager:
    def __init__(self, starting_point, ending_point):
        self.starting_point = starting_point
        self.ending_point = ending_point
        self.calculate_size()

    def calculate_size(self):
        self.width = self.ending_point[0] - self.starting_point[0]
        self.height = self.ending_point[1] - self.starting_point[1]

    def get_width(self):
        return self.width
    
    def get_height(self):
        return self.height
    
    def get_x_start_point(self):
        return self.starting_point[0]

    def get_y_start_point(self):
        return self.starting_point[1]

    def update_starting_point(self, new_starting_point, new_ending_point):
        dpg.configure_viewport(0, width=self.get_width(), height=self.get_height(), 
                       x_pos=self.get_x_start_point(), y_pos=self.get_y_start_point())
        
    def update_ending_point(self):
        self.calculate_size()
        pass
        
    def update_size_values(self, w, h):
        self.width = w
        self.height = h
        dpg.configure_viewport(0, width=w, height=h)

class HotkeyManager:
    def __init__(self, alpha_manager_handler: "AlphaManager", 
                 vpm_handler: "ViewPortManager", 
                 progress_bar_handler: "ProgressBar",
                 animation_manager_handler: "AnimationManager"):        
        # # Hotkeys (legacy)
        # keyboard.add_hotkey('v', self.start_animation_global)
        # keyboard.add_hotkey('ctrl+shift+g', self.enter_settings_mode)
        # # Rework some hotkeys to be accessable only from enter settings mode
        # keyboard.add_hotkey('ctrl+shift+o', self.alpha_up)
        # keyboard.add_hotkey('ctrl+shift+p', self.alpha_down)

        # Sequences
        self.sequences = {
            ('q','u','i','t') : self.exit_program,
            ('l','m','a','o') : self.color_change,
            ('l','i','n','e') : self.outline_toggle,
            ('p','p') : self.alpha_up,
            ('l','l') : self.alpha_down,
            ('k','k') : self.change_viewport_size_and_children,
            #zergi
            ('m5','v') : self.start_animation_global,
            #terranie
            ('m4','s','s') : self.start_animation_global,
            ('m4','r') : self.start_animation_global,
            ('`','v','s') : self.start_animation_global,
            #protosi
            ('m4','e') : self.start_animation_global
        # Ideas: add clicking for resizing vpm
        }
        # Sequences part
        self.max_seq_len = max(len(seq) for seq in self.sequences)
        self.buffer = deque(maxlen=self.max_seq_len)
        # Handlers
        self.alpha_manager_handler = alpha_manager_handler
        self.vpm_handler = vpm_handler
        self.progress_bar_handler = progress_bar_handler
        self.animation_manager_handler = animation_manager_handler
        # Settings mode
        self.is_in_settings_mode = False
        # Legacy click support
        self.last_click_x_y = (0, 0)
        self.is_in_p1_mode = True
        self.p1_x_y = (0, 0)
        self.p2_x_y = (0, 0)
        # Listeners
        self.keyboard_listener = keyboard.Listener(on_press=self.on_key_press)
        self.mouse_listener = mouse.Listener(on_click=self.on_click, on_scroll=self.on_scroll)
# --- Tokenisation ---
    def add_token(self, token):
        # print("token: ", token)
        self.buffer.append(token)
        matched = False

        for seq, callback in self.sequences.items():
            if len(self.buffer) >= len(seq) and tuple(list(self.buffer)[-len(seq):]) == seq:
                callback()
                self.buffer.clear()
                return
            elif seq[:len(self.buffer)] == tuple(self.buffer):
                matched = True

        if not matched:
            self.buffer.clear()
# --- Keyboard support ---
    def on_key_press(self, key):
        try:
            self.add_token(key.char.lower())
        except AttributeError:
            if key == keyboard.Key.ctrl_l:
                self.add_token("ctrl")
            elif key == keyboard.Key.shift_l:
                self.add_token("shift")
            elif key == keyboard.Key.alt_l:
                self.add_token("alt")
# --- Mouse support ---
    def on_click(self, x, y, button, pressed):
        if not pressed:
            return
        if button == mouse.Button.left:
            self.add_token("mouse_left")
        elif button == mouse.Button.right:
            self.add_token("mouse_right")
        elif button == mouse.Button.middle:
            self.add_token("mouse_middle")
        elif button == mouse.Button.x1:
            self.add_token("m5")
        elif button == mouse.Button.x2:
            self.add_token("m4")
# --- Scroll support ---
    def on_scroll(self, x, y, dx, dy):
        if dy > 0:
            self.add_token("scroll_up")
        elif dy < 0:
            self.add_token("scroll_down")
# --- General Part ---
    def start(self):
        self.keyboard_listener.start()
        self.mouse_listener.start()
        # self.keyboard_listener.join()
        # self.mouse_listener.join()
    def stop(self):
        self.keyboard_listener.stop()
        self.mouse_listener.stop()
    def enter_settings_mode(self):
        if self.is_in_settings_mode == True:
            self.exit_settings_mode()
            return
        self.is_in_settings_mode = True
        keyboard.hook(self.sequence_analyzer)
        mouse.Listener(on_click=self.save_xy_on_click).start()
        print("settings ON")

    def exit_settings_mode(self):
        self.is_in_settings_mode = False
        keyboard.unhook(self.sequence_analyzer)
        mouse.Listener(on_click=self.save_xy_on_click).stop()
        print("settings OFF")
        time.sleep(1)

    def exit_program(self):
        self.stop()
        dpg.destroy_context()
        print("Exiting program")
        sys.exit(0)
# --- Other part ---
    def save_xy_on_click(self, x, y, button, pressed):
        if pressed:
            self.last_click_x_y = (x, y)
            print(f"x: ", self.last_click_x_y[0], " y:", self.last_click_x_y[1])
        if self.is_in_p1_mode == True:
            self.p1_x_y = self.last_click_x_y
        else:
            self.p2_x_y = self.last_click_x_y

    def change_viewport_size_and_children(self):
        # vpm.update_values(self.p1_x_y, self.p2_x_y)
        vpm.update_size_values(vpm.get_width(), vpm.get_height() + 50)
        pass

    def start_animation_global(self):
        self.animation_manager_handler.trigger_event()

    def sequence_analyzer(self, action):
        if action.event_type != "down":
            return

        self.buffer.append(action.name)

        for seq, callback in self.sequences.items():
            if tuple(self.buffer) == seq:
                callback()
                self.buffer.clear()
                break

    def color_change(self):
        print("lmao")

    def alpha_up(self):
        self.alpha_manager_handler.update_alpha_channel_value(15)
    def alpha_down(self):
        self.alpha_manager_handler.update_alpha_channel_value(-15)

    def outline_toggle(self):
        my_outline = 3
        if self.progress_bar_handler.outline_width != 0:
            self.progress_bar_handler.update_size(new_outline_width = 0)
        else:
            self.progress_bar_handler.update_size(new_outline_width = my_outline)

# --- Objects Initializaton ---
wave_obj = sa.WaveObject.from_wave_file(r"C:\Users\Jakub\Desktop\Starcraft Shortcuts\python fun\bell_sound.wav")
alpha_manager = AlphaManager(ALPHA_CHANNEL)
vpm = ViewPortManager(START_POINT, END_POINT)
progress_bar = ProgressBar(BAR_COLOR, CANVAS_HEIGHT, CANVAS_WIDTH, OUTLINE_WIDTH)
animation_manager = AnimationManager(progress_bar, TARGET_FPS, ANIMATION_DURATION)
hotkey_manager = HotkeyManager(alpha_manager, vpm, progress_bar, animation_manager)
hotkey_manager.start()
# -------------------------
# --- Gui configuration ---
# -------------------------
dpg.create_context()
dpg.create_viewport(title='Canvas', always_on_top=True)
dpg.configure_viewport(0, width=vpm.get_width(), height=vpm.get_height(), 
                       x_pos=vpm.get_x_start_point(), y_pos=vpm.get_y_start_point())
dpg.set_viewport_decorated(False)
dpg.set_viewport_clear_color([0, 0, 0, 0])
dpg.setup_dearpygui()

with dpg.window(label="Canvas Window", width=vpm.get_width(), height=vpm.get_height(),
                no_title_bar=True, no_scrollbar=True, no_background=True, no_resize=True,
                no_focus_on_appearing=True, no_bring_to_front_on_focus=True) as main_window:
    with dpg.drawlist(width=vpm.get_width(), height=vpm.get_height()):
        dpg_bar = dpg.draw_rectangle(
            pmin=(progress_bar.get_x_pmin(), progress_bar.get_y_pmin()),
            pmax=(progress_bar.get_x_pmax(), progress_bar.get_y_pmax()),
            color=progress_bar.get_color(),
            fill=progress_bar.get_color()
        )

# --- Default Theme Change --- 
with dpg.theme() as global_theme:
    with dpg.theme_component(dpg.mvAll):
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, category=dpg.mvThemeCat_Core)
        dpg.add_theme_style(dpg.mvStyleVar_WindowBorderSize, progress_bar.get_outline(), category=dpg.mvThemeCat_Core)
        dpg.add_theme_color(dpg.mvThemeCol_Border, [0, 0, 0, 0], category=dpg.mvThemeCat_Core)
        dpg.add_theme_color(dpg.mvThemeCol_BorderShadow, [0, 0, 0, 0], category=dpg.mvThemeCat_Core)
dpg.bind_item_theme(main_window, global_theme)

dpg.show_viewport()
dpg.set_primary_window(window=main_window, value=True)

# ---------------------------------------------------
# --- WinApi Call part for alhpa and unclickable  ---
# ---------------------------------------------------
def find_dpg_hwnd_via_winapi(title_substring="Canvas"):
    hwnd = None
    def enum_callback(h, _):
        nonlocal hwnd
        if title_substring in win32gui.GetWindowText(h):
            hwnd = h
    win32gui.EnumWindows(enum_callback, None)
    return hwnd

# Wait for window to be created
time.sleep(0.5)
hwnd = find_dpg_hwnd_via_winapi()

# Makes app unclickable
WS_EX_TRANSPARENT = 0x00000020

# Try of setting styles via win api
if hwnd:
    # Unclickable + sth else
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                           win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED | WS_EX_TRANSPARENT)
    # Alhpa channel
    win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha_manager.alpha_channel_value, win32con.LWA_ALPHA)
    print("DearPyGui Window was found - alpha set, unclickable set.")
else:
    print("DearPyGui Window not found - no alpha, no unclickable.")

# -----------------
# --- Main Loop ---
# -----------------
dpg.hide_item(dpg_bar)
last_time = time.time()

# If need debug uncomment
# dpg.show_style_editor()

while dpg.is_dearpygui_running():
    now = time.time()
    dt = now - last_time
    if dt >= animation_manager.target_frame_time:
        animation_manager.animate(dt)
        last_time = now
        dpg.render_dearpygui_frame()
    else:
        time.sleep(animation_manager.target_frame_time - dt)

dpg.destroy_context()
