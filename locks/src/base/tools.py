from base import log

def import_install(module:str):
    log.write(f"IMPORT - checking module '{module}'")
    try:
        __import__(module)
        log.write(f"IMPORT - module '{module}' is already installed")
    except ImportError:
        try:
            log.write(f"IMPORT - module '{module}' not found. Trying to install it")
            import mip
            mip.install(module)
            __import__(module)
            log.write(f"IMPORT - module '{module}' successfully installed")
        except Exception as e:
            raise ImportError(f"Failed to import module '{module}'").with_traceback(e.__traceback__)

if __name__ == "__main__":
    import_install("umqtt.simple")
