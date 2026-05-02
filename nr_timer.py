import tkinter
import datetime
from time import monotonic, sleep
from pynput.keyboard import Listener, Key, KeyCode
import threading

import os
import sys
from pathlib import Path

import pynput_wrapper

# Arbitrary update period  
UPDATE_T_MS     = 100

# Config file name
POS_CFG_FILE        = 'position.cfg'
KEY_CFG_FILE        = 'keys.cfg'

# Note: State A and C are functionally the same, and B and D are functionally 
# the same, only differentiated for future use.
STATE_A_STOPPED = 1
STATE_B_RUNNING = 2
STATE_C_WAITING = 3
STATE_D_RUNNING = 4
STATE_E_AUTO    = 5
STATE_F_DONE    = 6

# Create main object, must occur before initialization of variables apparently
main_window = tkinter.Tk()
main_window.title("Nightreign Timer")
main_window.overrideredirect(True)

# Default Keybinds
rewind_key      = Key.f3
fforward_key    = Key.f4
start_key       = Key.f5
stop_key        = Key.f6
auto_key        = Key.f7

DEF_FONT = ("Arial", 9)
LARGER_FONT = ("Arial", 14)

def get_display_txt( key : Key | KeyCode ) -> str:
    """Get text for representing a key in the GUI"""
    if type (key) == Key:
        return key.name.upper()
    elif type (key) == KeyCode:
        return str(key).upper().strip("'")
    else:
        print("Invalid key received in get_display_txt") 

if sys.platform == 'win32':
    # Only for windows: To allow window to exist on taskbar
    # Snippet from (what I assume is an) AI summary at
    # https://www.daniweb.com/hardware-and-software/microsoft-windows/threads/520737/using-overrideredirect-on-a-tkinter-window
    import ctypes

    GWL_EXSTYLE      = -20
    WS_EX_APPWINDOW  = 0x00040000
    WS_EX_TOOLWINDOW = 0x00000080
    SWP_NOMOVE       = 0x0001
    SWP_NOSIZE       = 0x0002
    SWP_NOZORDER     = 0x0004
    SWP_FRAMECHANGED = 0x0020
    main_window.update_idletasks()

    hwnd = main_window.winfo_id()
    user32 = ctypes.windll.user32

    exstyle = user32.GetWindowLongW( hwnd, GWL_EXSTYLE )
    exstyle = (exstyle | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
    user32.SetWindowLongW( hwnd, GWL_EXSTYLE, exstyle )
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED )

    # Nudge the shell to refresh the taskbar button
    main_window.withdraw(); main_window.deiconify()

    cfg_loc = os.getenv('LocalAppData') + '\\nightreign timer\\'
    try:
        os.mkdir( cfg_loc )
    except FileExistsError:
        pass
    os.chdir( cfg_loc )

    def load_position_cfg():
        """Helper function to read the postion cfg and adjust the window 
        position accordingly"""
        f = open( cfg_loc + POS_CFG_FILE, 'r' )
        pos = f.read()
        f.close()
        main_window.geometry( pos )
        print( "Loading pos: ", pos )
        return

    def assign_key_from_cfgstr( action:str, key_keycode:str ):
        """Helper function to bind keys.
        
        @action: one of five fixed strings 
        ('rewind', 'fforward', 'start', 'stop', 'auto')
        @key_keycode: the string paired with the action in the cfg
        """
        global rewind_key, fforward_key, start_key, stop_key, auto_key
        k = pynput_wrapper.str_to_key_or_keycode( key_keycode )
        
        # Check if the key is already assigned.
        current_key_list = [rewind_key, 
                            fforward_key, 
                            start_key, 
                            stop_key, 
                            auto_key]

        match action:
            case 'rewind':
                rewind_key = k
            case 'fforward':
                fforward_key = k
            case 'start':
                start_key = k
            case 'stop':
                stop_key = k
            case 'auto':
                auto_key = k
            case _:
                print("Error found in cfg file?")
        return

    def load_key_cfg():
        """Helper function to read in keybinding config file and apply 
        keybinds."""
        f = open( cfg_loc + KEY_CFG_FILE, 'r' )
        keycfgs = f.readlines()
        f.close()
        # print(keycfgs)
        for line in keycfgs:
            text = line.strip('\n')
            pair = tuple( text.split(':') )
            if '\\' in pair[1]:
                # Handling a special case
                kc = '\\'
            else:
                kc = pair[1][1:-1]
            print("Read from cfg:\t", pair[0], kc )
            assign_key_from_cfgstr( pair[0], kc )
        print("Keybinds loaded")
        return

    def load_settings():
        """Read all config files (position, keybinds) and apply them."""
        cfgs = os.listdir()
        if POS_CFG_FILE not in cfgs:
            print("No cfg found yet")
        else:
            load_position_cfg()

        if KEY_CFG_FILE not in cfgs:
            print("No keybind cfg found yet, creating")
            save_binds()
        else:
            load_key_cfg()
        return
        
    def save_location( event ):
        """Save position cfg file, called when movement of window detected.
        TODO: Set this to not apply as rapidly as it does now."""
        if not Path( cfg_loc ).is_dir():
            os.mkdir( cfg_loc )
        else:
            print("Saving pos cfg...")
        pos =   '+' + main_window.geometry().split('+')[1] +\
                '+' + main_window.geometry().split('+')[2]
        f = open( cfg_loc + POS_CFG_FILE, 'w' )
        f.write( pos )
        f.close()
        print( pos )
        return
    
    def save_binds():
        """Update the keybind cfg file. Done when closing the keybind window."""
        global rewind_key, fforward_key, start_key, stop_key, auto_key
        if not Path( cfg_loc ).is_dir():
            os.mkdir( cfg_loc )
        f = open( cfg_loc + KEY_CFG_FILE, 'w' )

        txt = 'rewind:' + pynput_wrapper.key_or_keycode_to_str( rewind_key ) + '\n' +\
        'fforward:' + pynput_wrapper.key_or_keycode_to_str( fforward_key ) + '\n' +\
        'start:' + pynput_wrapper.key_or_keycode_to_str( start_key ) + '\n' +\
        'stop:' + pynput_wrapper.key_or_keycode_to_str( stop_key ) + '\n' +\
        'auto:' + pynput_wrapper.key_or_keycode_to_str( auto_key ) + '\n'

        print("Saving:\n", txt)

        f.write(txt)
        f.close()
        return

    def move_window( event ):
        main_window.geometry(f'+{event.x_root-110}+{event.y_root-25}')

    def move_up( event ):
        x = '+' + main_window.geometry().split('+')[1]
        y = '+' + str( int( main_window.geometry().split('+')[2] ) -  10 )
        main_window.geometry(x+y)
        save_location( event )

    def move_left( event ):
        x = '+' + str( int( main_window.geometry().split('+')[1] ) -  30 )
        y = '+' + main_window.geometry().split('+')[2]
        main_window.geometry(x+y)
        save_location( event )

    def move_right( event ):
        x = '+' + str( int( main_window.geometry().split('+')[1] ) +  30 )
        y = '+' + main_window.geometry().split('+')[2]
        main_window.geometry(x+y)
        save_location( event )

    def move_down( event ):
        x = '+' + main_window.geometry().split('+')[1]
        y = '+' + str( int( main_window.geometry().split('+')[2] ) +  10 )
        main_window.geometry(x+y)
        save_location( event )

else:
    def move_window( event ):
        main_window.geometry(f'+{event.x_root-110}+{event.y_root-25}')

    def move_up( event ):
        x = '+' + main_window.geometry().split('+')[1]
        y = '+' + str( int( main_window.geometry().split('+')[2] ) -  10 )
        main_window.geometry(x+y)

    def move_left( event ):
        x = '+' + str( int( main_window.geometry().split('+')[1] ) -  30 )
        y = '+' + main_window.geometry().split('+')[2]
        main_window.geometry(x+y)

    def move_right( event ):
        x = '+' + str( int( main_window.geometry().split('+')[1] ) +  30 )
        y = '+' + main_window.geometry().split('+')[2]
        main_window.geometry(x+y)

    def move_down( event ):
        x = '+' + main_window.geometry().split('+')[1]
        y = '+' + str( int( main_window.geometry().split('+')[2] ) +  10 )
        main_window.geometry(x+y)

# Bind the title bar to the move window function
main_window.bind('<B1-Motion>', move_window)
main_window.bind('<B1-ButtonRelease>', save_location )
# Bind arrow keys to move the window manually
main_window.bind('<Up>', move_up)
main_window.bind('<Left>', move_left)
main_window.bind('<Right>', move_right)
main_window.bind('<Down>', move_down)

main_window.wm_attributes("-topmost", 1 )
main_window.wm_attributes("-alpha", 0.7 )
main_window.configure(bg="black")

current_state = tkinter.IntVar( )
current_state.set( STATE_A_STOPPED )
circle_events = 0

starttime_dv = tkinter.DoubleVar()
starttime_dv.set( monotonic() )

t_next_event_s = tkinter.DoubleVar( )
timer_val = tkinter.DoubleVar( )
timer_val.set( 0 )

is_window_open = tkinter.BooleanVar( )
is_window_open.set(False)

# How keybinds are implemented without focus being on the tkinter application 
def oofocus_handler( key ):
    """Top level handler for actions"""
    if is_window_open.get():
        print("Window open, paused global key listener")
        return
    
    if current_state.get() == STATE_A_STOPPED:
        state_A_handler ( key )
    elif current_state.get() == STATE_B_RUNNING:
        state_B_handler ( key )
    elif current_state.get() == STATE_C_WAITING:
        state_C_handler ( key )
    elif current_state.get() == STATE_D_RUNNING:
        state_D_handler ( key )
    elif current_state.get() == STATE_E_AUTO:
        state_E_handler ( key )
    elif current_state.get() == STATE_F_DONE:
        state_F_handler ( key )
    return 

def state_A_handler( key ) :
    global start_key, stop_key
    # Start of run/not running
    if key == start_key: # Start key
        restart_time()
        return 
    elif key == stop_key: # Stop Key; do nothing
        return 
    return

# Only used for crashes or quitouts where the run ends unexpectedly
def state_B_handler( key ) :
    global rewind_key, fforward_key, start_key, stop_key
    # Run is ongoing
    if key == rewind_key:
        t_next_event_s.set( t_next_event_s.get() +5 )
        print("Time till next event:", t_next_event_s.get())
    if key == fforward_key:
        t_next_event_s.set( max( t_next_event_s.get() -5, -0.01 ))
        print("Time till next event:", t_next_event_s.get())
    if key == start_key: # Start key; do nothing
        return 
    if key == stop_key:
        # Stop 
        stop_timer_end_run()
        return
    return

def state_C_handler( key ):
    global start_key, stop_key, auto_key
    if key == start_key: # Continue key
        print("Continuing day 2")
        continue_day_two()
        return
    if key == stop_key: # RIP Run & points
        stop_timer_end_run()
        return
    elif key == auto_key:
        enter_auto_e()
        return
    return
    
# Only used for crashes or quitouts where the run ends unexpectedly
def state_D_handler( key ): 
    global rewind_key, fforward_key, start_key, stop_key
    if key == rewind_key:
        t_next_event_s.set( t_next_event_s.get() +5 )
        print("Time till next auto event:", t_next_event_s.get())
    if key == fforward_key:
        t_next_event_s.set( max( t_next_event_s.get() -5, 0 ))
        print("Time till next auto event:", t_next_event_s.get())    
    if key == start_key: # Start key; do nothing
        return
    if key == stop_key:
        stop_timer_end_run()
        return
    return

def enter_auto_e():
    print("Preparing auto start day 2...")
    starttime_dv.set( monotonic() )
    current_state.set( STATE_E_AUTO )
    t_next_event_s.set( 30 )
    # Begin Updates again
    auto_update_display()
    timer_display.config(foreground = 'gray')
    return

def state_E_handler ( key ):
    global rewind_key, fforward_key, stop_key
    if key == rewind_key:
        t_next_event_s.set( t_next_event_s.get() +5 )
        print("Time till next auto event:", t_next_event_s.get())
    if key == fforward_key:
        t_next_event_s.set( max( t_next_event_s.get() -5, 0 ))
        print("Time till next auto event:", t_next_event_s.get())      
    if key == stop_key:
        stop_timer_end_run()
        return
    return

def state_F_handler ( key ):
    global start_key, stop_key
    # Run ended, current functionally same as A but with room for features
    if key == start_key: # Start key
        restart_time()
        return
    elif key == stop_key: # Stop Key; do nothing
        stop_timer_end_run()
        return
    return   

def timer_reset():
    timer_display.config(foreground = 'aquamarine1', text='00:00')

def stop_timer_end_run():
    # Stop display from updating
    current_state.set( STATE_A_STOPPED )
    print("Stopped")
    main_window.after( 150, timer_reset )
    return

def restart_time():
    # Set a new start time, and begin a new elapsed counter.
    print("Starting")
    starttime_dv.set( monotonic() )
    timer_display.config(foreground = 'aquamarine1')
    t_next_event_s.set( 270 )
    current_state.set( STATE_B_RUNNING )
    # Begin autoupdate loop
    main_window.after( UPDATE_T_MS , auto_update_display )
    return

def pause_enter_state_C():
    print("Entering state C")
    current_state.set( STATE_C_WAITING )
    return

def second_circle_t():
    starttime_dv.set( monotonic() )
    t_next_event_s.set( 390 )
    timer_display.config( foreground = 'yellow' )
    return

def continue_day_two():
    print("Starting day 2")
    starttime_dv.set( monotonic() )
    current_state.set( STATE_D_RUNNING )
    t_next_event_s.set( 270 )
    # Begin Updates again
    auto_update_display()
    timer_display.config(foreground = 'aquamarine1')
    return

def enter_state_f():
    print("Entering state F")
    current_state.set( STATE_F_DONE )
    return

def elapse_time():
    # Calculating time: We want TimeToNextEvent - Elapsed time 
    # Elapsed time is ( Current time - Start Time) 
    main_window.after( 50, elapse_time )
    if current_state.get( ) == STATE_A_STOPPED:
        return
    elif current_state.get( ) == STATE_C_WAITING:
        return
    
    val = t_next_event_s.get() - ( round( monotonic() - starttime_dv.get() ) )
    if val < 0:
        timer_val.set( 0 )
        if ( timer_display.cget('foreground') == 'aquamarine1' ): 
            second_circle_t()
        elif ( timer_display.cget('foreground') == 'yellow' 
              ) and current_state.get() == STATE_B_RUNNING:
            # Entering pause phase
            pause_enter_state_C()
        elif ( timer_display.cget('foreground') == 'yellow' 
              ) and current_state.get() == STATE_D_RUNNING:
            # no more events required to track, enter state F
            # a pause state for evaluation (unused)
            enter_state_f()
        elif ( timer_display.cget('foreground') == 'gray' ):
            # Auto enter day 2
            continue_day_two()
    else:
        timer_val.set( val )
    return

def auto_update_display():
    """Updates the display and shedules refreshes. If stopped (seen as flag),
    then do nothing."""

    # Schedule next auto update
    main_window.after( UPDATE_T_MS, auto_update_display )

    if current_state.get( ) == STATE_A_STOPPED:
        return
    elif current_state.get( ) == STATE_C_WAITING:
        display_t = str ( "00:00" )
        timer_display.config( text = display_t )
        return
    
    display_t = str ( datetime.timedelta( seconds = timer_val.get() ) )[2:]
    timer_display.config( text = display_t )

def close_window( event ):
    main_window.destroy()

def close_window_btn( ):
    main_window.destroy()

l = Listener( on_press=oofocus_handler )

def start_listener():
    print("Key listener started")
    l.start()
    l.join()

# For Keybinds that must work without focus on the window 
def make_thread() -> threading.Thread :
    global listener_thread
    listener_thread = threading.Thread(target=start_listener, daemon=True)

def start_thread():
    global listener_thread
    print("Global Keybinds starting")
    make_thread()
    listener_thread.start()

def close_window_protocol( window: tkinter.Toplevel ):
    is_window_open.set(False)
    window.destroy()

def close_window_save_protocol( window: tkinter.Toplevel ):
    is_window_open.set(False)
    save_binds()
    window.destroy()

def open_help_window():
    global rewind_key, fforward_key, start_key, stop_key, auto_key
    is_window_open.set(True)
    help_window = tkinter.Toplevel(main_window)
    help_window.title("How to use")

    help_window.wm_attributes("-alpha", 0.9 )
    help_window.configure(bg="black")
    help_window.grab_set()

    x = main_window.winfo_x()
    y = main_window.winfo_y()
    help_window.geometry("+%d+%d" %(x,y+50))

    help_window.protocol( "WM_DELETE_WINDOW", 
                         lambda:close_window_protocol( help_window ) )

    txt = get_display_txt(rewind_key) +\
    ': Rewind timer 5 seconds (use if you started too early)\n\n' +\
    get_display_txt(fforward_key) +\
    ': Forward timer 5 seconds (use if you started too late)\n\n' +\
    get_display_txt(start_key) +\
    ': Start timer/continue timer on day 2.\n' +\
    'Press when you load into a run on the spectral hawk, or when day 2 starts.\n\n' +\
    get_display_txt(stop_key) + ': Stop timer\n' +\
    'Press to stop and reset the timer (use if your run ends upexpectedly)\n\n' +\
    get_display_txt(auto_key) + ': Prepare for day 2 timer\n' +\
    'Use when dormant power appears after night 1 boss to prestart timer.\n' +\
    'Can use the Rewind and Forward keys to adjust in this state.\n\n' +\
    """Other operation:
With focus on the window, use arrow keys to move the window
Or drag the window with lmb+cursor

To close the program, press Esc while focus is on the window 
or press the 'x' in top right corner.

To change the keys, use the 'Keybinds' button. Mouse keys are 
not directly supported, but you can use other software to map 
your mousekey to a key.'
"""

    help_text = tkinter.Label(  help_window, height=25, width=70, 
                                font= LARGER_FONT,
                                text=txt,
                                background = 'black',
                                foreground = 'gainsboro',
                                justify='left' )
    help_text.grid( row=0, column = 0 )
    return

def open_binding_window():
    global rewind_key, fforward_key, start_key, stop_key, auto_key
    is_window_open.set(True)
    keybind_window = tkinter.Toplevel(main_window)
    keybind_window.title("Configure Keybinds")
    keybind_window.wm_attributes("-alpha", 0.9 )
    keybind_window.configure(bg="black")
    keybind_window.grab_set()
    x = main_window.winfo_x()
    y = main_window.winfo_y()
    keybind_window.geometry("+%d+%d" %(x,y+50))

    keybind_window.protocol( "WM_DELETE_WINDOW", 
                            lambda:close_window_save_protocol( keybind_window ) )

    text_frame = tkinter.LabelFrame(keybind_window)
    text_frame.grid(row=0, column=0 )
    keybind_instructions = tkinter.Label( text_frame, height=6, width=25, font=DEF_FONT,
                                text="""Press a button and follow with
a Key to rebind an action.
    
Pressing Esc will cancel.""",
                                background = 'black',
                                foreground = 'gainsboro',
                                justify='left',
                                padx=10, pady=1)
    keybind_instructions.grid( row=0, column= 0, columnspan=99, sticky='n' )

    keybinds_frame = tkinter.LabelFrame(keybind_window,
                                        background = 'black',
                                        foreground = 'gainsboro',)
    keybinds_frame.grid(row=1,column=0)

    rewind_label = tkinter.Label( keybinds_frame, height=1, width=10, font=DEF_FONT,
                                text="Rewind 5s",
                                background = 'dim gray',
                                foreground = 'snow',
                                justify='left', padx=1, pady=1)
    rewind_label.grid( row = 0, column=0, sticky='e')
    rewind_bind_btn = tkinter.Button(   keybinds_frame, height=1, width=12,
                                        text= get_display_txt(rewind_key),
                                        justify='center' )
    rewind_bind_btn.grid(row=0, column=1, sticky='w' )
    
    fforward_label = tkinter.Label( keybinds_frame, height=1, width=10, font=DEF_FONT,
                                text="Skip 5s",
                                background = 'dim gray',
                                foreground = 'snow',
                                justify='left', padx=1, pady=1)
    fforward_label.grid( row = 1, column=0, sticky='e')
    fforward_bind_btn = tkinter.Button(   keybinds_frame, height=1, width=12,
                                        text= get_display_txt(fforward_key),
                                        justify='center' )
    fforward_bind_btn.grid(row=1, column=1, sticky='w' )
    
    start_label = tkinter.Label( keybinds_frame, height=1, width=10, font=DEF_FONT,
                                text="Start",
                                background = 'dim gray',
                                foreground = 'snow',
                                justify='left', padx=1, pady=1)
    start_label.grid( row = 2, column=0, sticky='e')
    start_bind_btn = tkinter.Button(   keybinds_frame, height=1, width=12,
                                        text= get_display_txt(start_key),
                                        justify='center' )
    start_bind_btn.grid(row=2, column=1, sticky='w' )
    
    stop_label = tkinter.Label( keybinds_frame, height=1, width=10, font=DEF_FONT,
                                text="Stop",
                                background = 'dim gray',
                                foreground = 'snow',
                                justify='left', padx=1, pady=1)
    stop_label.grid( row = 3, column=0, sticky='e')
    stop_bind_btn = tkinter.Button(   keybinds_frame, height=1, width=12,
                                        text= get_display_txt(stop_key),
                                        justify='center' )
    stop_bind_btn.grid(row=3, column=1, sticky='w' )
    
    auto_label = tkinter.Label( keybinds_frame, height=1, width=10, font=DEF_FONT,
                                text="AutoDay2",
                                background = 'dim gray',
                                foreground = 'snow',
                                justify='left', padx=1, pady=1)
    auto_label.grid( row = 4, column=0, sticky='e')
    auto_bind_btn = tkinter.Button(   keybinds_frame, height=1, width=12,
                                        text= get_display_txt(auto_key),
                                        justify='center' )
    auto_bind_btn.grid(row=4, column=1, sticky='w' )

    defaults_button = tkinter.Button(keybinds_frame, height =1, width = 14, 
                                     font = ("Helvetica", 8),
                                     text='Restore Defaults', justify='center')
    defaults_button.grid( row = 99, columnspan= 99)

    def refresh_button_labels():
        rewind_bind_btn.configure( text=get_display_txt(rewind_key) ) 
        fforward_bind_btn.configure( text=get_display_txt(fforward_key) ) 
        start_bind_btn.configure( text=get_display_txt(start_key) ) 
        stop_bind_btn.configure( text=get_display_txt(stop_key) ) 
        auto_bind_btn.configure( text=get_display_txt(auto_key) ) 
        return

    def set_default_keybinds():
        global rewind_key, fforward_key, start_key, stop_key, auto_key
        rewind_key      = Key.f3
        fforward_key    = Key.f4
        start_key       = Key.f5
        stop_key        = Key.f6
        auto_key        = Key.f7
        print("Default Keybinds set")
        refresh_button_labels()
        return
    
    def start_binding( action: str, current_key:Key|KeyCode = None):
        global rewind_key, fforward_key, start_key, stop_key, auto_key

        def get_key( key ) -> Key:
            global rewind_key, fforward_key, start_key, stop_key, auto_key

            if key == Key.esc:
                print("Canceled")
                return False # Stop the listener
            
            # Check if key is already used elsewhere
            existing_binds = [rewind_key,
                              fforward_key,
                              start_key,
                              stop_key,
                              auto_key]
            
            # If it is used, give the old action the current assigned keybind
            # and give the current action the new keybind
            for idx, used_bind in enumerate( existing_binds ):
                if key == used_bind:
                    print("Found bind already in use, swapping")
                    match idx:
                        case 0:
                            rewind_key = current_key
                        case 1:
                            fforward_key = current_key
                        case 2:
                            start_key = current_key
                        case 3:
                            stop_key = current_key
                        case 4:
                            auto_key = current_key
            
            match action:
                case 'rewind':
                    print("binding rewind key")
                    rewind_key = key
                case 'fforward':
                    print("binding fast forward key")
                    fforward_key = key
                case 'start':
                    print("binding start key")
                    start_key = key
                case 'stop':
                    print("binding stop key")
                    stop_key = key
                case 'auto':
                    print("binding auto key")
                    auto_key = key
                case _:
                    print("Error found in cfg file?")
            return False # Stop the listener

        tempkey_listener = Listener( on_press=get_key )
        tempkey_listener.start()
        tempkey_listener.join()

        refresh_button_labels()
        return
    
    defaults_button.configure(command= set_default_keybinds )
    rewind_bind_btn.configure( command = lambda:start_binding('rewind', rewind_key ))
    fforward_bind_btn.configure( command = lambda:start_binding('fforward', fforward_key ))
    start_bind_btn.configure( command = lambda:start_binding('start', start_key ))
    stop_bind_btn.configure( command = lambda:start_binding('stop', stop_key ))
    auto_bind_btn.configure( command = lambda:start_binding('auto', auto_key ))

    return

timer_display = tkinter.Label(  main_window, 
                                text = '00:00',
                                font =  25,
                                background = 'black',
                                foreground = 'aquamarine1',
                                height=1, width=20,
                                justify='left'
                            )
timer_display.grid( padx= 2, pady= 1, sticky='w',
                    column = 0,
                    row = 1,
                    columnspan= 999 )

help_btn = tkinter.Button(  main_window, 
                            text='Help', 
                            command=open_help_window, 
                            bg='black', 
                            fg='gainsboro')
help_btn.grid(column=0, row=0, sticky='nw')

keybinds_btn = tkinter.Button(  main_window,
                                text='Keybinds',
                                command= open_binding_window,
                                bg = 'black',
                                fg = 'gainsboro'
                                )
keybinds_btn.grid(column=1, row=0, sticky='nw')

close_button = tkinter.Button(  main_window, 
                                text=' x ', 
                                command=close_window_btn, 
                                bg='tomato1', 
                                fg='gainsboro'
                                )
close_button.grid(column=999, row=0, sticky='ne')

main_window.bind('<Escape>', close_window)


start_thread()

load_settings()

main_window.after( 50, elapse_time )
main_window.mainloop()
