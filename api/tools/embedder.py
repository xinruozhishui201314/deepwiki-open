import adalflow as adal
import logging
from api.config import configs, get_embedder_type
from api.custom_model_client import CustomModelClient


def get_embedder(is_local_ollama: bool = False, use_google_embedder: bool = False, embedder_type: str = None) -> adal.Embedder:
    """Get embedder based on configuration or parameters.
    
    Args:
        is_local_ollama: Legacy parameter for Ollama embedder
        use_google_embedder: Legacy parameter for Google embedder  
        embedder_type: Direct specification of embedder type ('ollama', 'google', 'openai')
    
    Returns:
        adal.Embedder: Configured embedder instance
    """
    logging.info("Getting embedder")
    logging.info(f"Embedder type: {embedder_type}")
    # Determine which embedder config to use
    if embedder_type:
        if embedder_type == 'ollama':
            embedder_config = configs["embedder_ollama"]
        elif embedder_type == 'google':
            embedder_config = configs["embedder_google"]
        elif embedder_type == 'gptoss':
            embedder_config = configs["embedder_gptoss"]
        else:  # default to openai
            embedder_config = configs["embedder"]
    elif is_local_ollama:
        embedder_config = configs["embedder_ollama"]
    elif use_google_embedder:
        embedder_config = configs["embedder_google"]
    else:
        # Auto-detect based on current configuration
        current_type = get_embedder_type()
        if current_type == 'ollama':
            embedder_config = configs["embedder_ollama"]
        elif current_type == 'google':
            embedder_config = configs["embedder_google"]
        elif current_type == 'gptoss':
            embedder_config = configs["embedder_gptoss"]
        else:
            embedder_config = configs["embedder"]

    # --- Initialize Embedder ---
    logging.info(f"Initializing embedder with config: {embedder_config}")
    model_client = embedder_config["model_client"]
    logging.info(f"Using model client: {model_client}")

    try:
        if "initialize_kwargs" in embedder_config:
            model_client = model_client(**embedder_config["initialize_kwargs"])
        else:
            model_client = model_client()
    except Exception as e:
        logging.error(f"Error initializing embedder: {e}")
        raise e
    
    logging.info(f"model_client: {model_client}")
    # Create embedder with basic parameters
    embedder_kwargs = {"model_client": model_client, "model_kwargs": embedder_config["model_kwargs"]}
    logging.info(f"embedder_kwargs: {embedder_kwargs}")
    embedder = adal.Embedder(**embedder_kwargs)
    logging.info(f"embedder: {embedder}")
    # Set batch_size as an attribute if available (not a constructor parameter)
    if "batch_size" in embedder_config:
        embedder.batch_size = embedder_config["batch_size"]
        logging.info(f"embedder.batch_size: {embedder.batch_size}") 
    return embedder
