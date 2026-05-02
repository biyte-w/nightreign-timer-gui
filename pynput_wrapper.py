from pynput.keyboard import Key, KeyCode

""" Keys that don't work immediately for some reason:
   Keys that are of type <enum 'Key'> 
       Spacebar:       gives value of ' ', can be created .from_char(' ')
       Key.media_play_pause:    cannot convert keycode 179 back into key
       Key.media_stop:          cannot convert keycode 178 back into key
       Key.media_previous:      cannot convert keycode 177 back into key
       Key.media_next:          cannot convert keycode 176 back into key
       Key.media_volume_up:     cannot convert keycode 175 back into key
       Key.media_volume_down:   cannot convert keycode 174 back into key
       Key.media_volume_mute:   cannot convert keycode 173 back into key
       Right Control:           cannot convert keycode 163 back into key
       Numlock:                 cannot convert keycode 144 back into key
       Delete:                  cannot convert keycode 46 back into key
       Insert:                  cannot convert keycode 45 back into key
       PrtScrn:                 cannot convert keycode 44 back into key
       Down:                    cannot convert keycode 40 back into key
       Right:                   cannot convert keycode 39 back into key
       Up:                      cannot convert keycode 38 back into key
       Left:                    cannot convert keycode 37 back into key
       Home:                    cannot convert keycode 36 back into key
       End:                     cannot convert keycode 35 back into key
       PgDn:                    cannot convert keycode 34 back into key
       PgUp:                    cannot convert keycode 33 back into key
    Other keys:
        Keypad 5??              as a string is '<12>' for some reason
"""

def val_requires_direct_tl( keyval_str : str ) -> bool:
    """Will not handle spacebar as that special character is of type enum key
    but can be handled via it's value being sent to from_char

    @keyval: the value attribute of a Key class object as str, or as read
    from a config file. 
    """
    try:
        # Doubles as a check for digits, deals with cfg string and Key value 
        val = int( str( keyval_str ).strip("<>") )
    except:
        return False
    match val:
        case 12:
            return True
        case 33:
            return True
        case 34:
            return True
        case 35:
            return True
        case 36:
            return True
        case 37:
            return True
        case 38:
            return True
        case 39:
            return True
        case 40:
            return True
        case 44:
            return True
        case 45:
            return True
        case 46:
            return True
        case 144:
            return True
        case 163:
            return True
        case 173:
            return True
        case 174:
            return True
        case 175:
            return True
        case 176:
            return True
        case 177:
            return True
        case 178:
            return True
        case 179:
            return True
        case _:
            return False

def get_special_key_from_value ( value:str ) -> Key:
    """Lookup table for a Key.value to the corresponding key. 
    Not sure why this has to exist, but for some reason you cannot directly
    construct certain Keys using Key(KeyCode(val)). 
    
    This should only be used if the Key can't be made with corresponding value
    but does tries to handle values Key that can be able to be handled directly.
    
    @value: string form of config the Key's KeyCode, stripped of <> brackets
    
    @retval: corresponding Key object as seen by pynput Listener"""
    match value:
        case '12':
            # Doesn't seem to be working for some reason.
            return KeyCode.from_vk(12)
        case '33':
            return Key.page_up
        case '34':
            return Key.page_down
        case '35':
            return Key.end
        case '36':
            return Key.home
        case '37':
            return Key.left
        case '38':
            return Key.up
        case '39':
            return Key.right
        case '40':
            return Key.down
        case '44':
            return Key.print_screen
        case '45':
            return Key.insert
        case '46':
            return Key.delete
        case '144':
            return Key.num_lock
        case '163':
            return Key.ctrl_r
        case '173':
            return Key.media_volume_mute
        case '174':
            return Key.media_volume_down
        case '175':
            return Key.media_volume_up
        case '176':
            return Key.media_next
        case '177':
            return Key.media_previous
        case '178':
            return Key.media_stop
        case '179':
            return Key.media_play_pause
        case _:
            if value.isdigit():
                return Key( KeyCode( int(value) ) )
            else:
                print("Wrong value")
    return

def key_or_keycode_to_str( key: Key|KeyCode ) -> str:
    """Used for translating a key to a string to save to config file.
    @key: a Key or KeyCode as read in from keyboard using they pynput Listener.
    
    @Retvals:
    Special case, Spacebar will return ' '
    Other keys of class Key will return their numeric keycode value as a str
    Character inputs show up as KeyCodes and will return str(self).
    """
    if key == Key.space:
        return str(key.value)
    elif type(key) == Key:
        return str(key.value)
    elif type(key) == KeyCode:
        return str(key)
    else:
        return "ERROR"

def str_to_key_or_keycode( cfgcode: str ) -> Key|KeyCode:
    """Takes a string, usually from config file, and translates to a Key or 
    a KeyCode char as seen by a pynput Listener event.
    
    @cfgcode: str as read from config, or formatted from a Key.value/KeyCode
    
    @retval a Key or KeyCode pertaining to the configuration file string.
    """
    # Deal with spacebar special case first
    if cfgcode == ' ':
        print("Found spacebar key")
        return Key.space
    # Values pertaining to Class Key
    elif cfgcode.isdigit() and len(cfgcode)> 1:
        # Check if requires special handling
        if val_requires_direct_tl( cfgcode ):
            return get_special_key_from_value ( cfgcode )
        else:# Regular Key class member can be constructed from the value
            return Key( KeyCode( int(cfgcode) ) )
    # Regular character KeyCode
    else: 
        return KeyCode.from_char( cfgcode )
