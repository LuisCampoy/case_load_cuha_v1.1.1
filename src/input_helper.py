# input_helper Script
# Script created 02/01/2026
# Last updated 02/01/2026

from typing import Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)

def get_yes_no_input(prompt: str, default: Optional[bool] = None, max_attempts: int = 3) -> bool:
    '''
    Prompt user for yes/no input with validation and retry logic.
    Args:
        prompt: The message to display to the user
        default: Default value if user just presses Enter (None = no default)
        max_attempts: Maximum number of invalid attempts before raising error
    Returns:
        bool: True for yes, False for no
    Raises:
        ValueError: If max_attempts exceeded with invalid input
    '''
    default_hint = ""
    if default is not None:
        default_hint = " [Y/n]" if default else " [y/N]"
    
    full_prompt = f"{prompt}{default_hint}: "
    
    for attempt in range(max_attempts):
        try:
            user_input = input(full_prompt).strip().lower()
            
            # Handle empty input with default
            if not user_input and default is not None:
                logger.debug(f"Using default value: {default}")
                return default
            
            # Validate input
            if user_input in ('y', 'yes'):
                return True
            elif user_input in ('n', 'no'):
                return False
            else:
                remaining = max_attempts - attempt - 1
                if remaining > 0:
                    logger.warning(f"Invalid input '{user_input}'. Please enter 'y' or 'n'. {remaining} attempts remaining.")
                else:
                    logger.error(f"Invalid input '{user_input}'. Max attempts reached.")
                    raise ValueError(f"Invalid input after {max_attempts} attempts")
        except EOFError:
            logger.error("EOF detected. Unable to read user input.")
            if default is not None:
                logger.info(f"Using default value: {default}")
                return default
            raise ValueError("Unable to read user input and no default provided")
        except KeyboardInterrupt:
            logger.info("Operation cancelled by user (Ctrl+C)")
            raise
    
    raise ValueError(f"Failed to get valid input after {max_attempts} attempts")


def get_integer_input(prompt: str, min_value: Optional[int] = None, max_value: Optional[int] = None, max_attempts: int = 3) -> int:
    '''
    Prompt user for integer input with validation and range checking.
    Args:
        prompt: The message to display to the user
        min_value: Minimum acceptable value (inclusive)
        max_value: Maximum acceptable value (inclusive)
        max_attempts: Maximum number of invalid attempts before raising error
    Returns:
        int: The validated integer input
    Raises:
        ValueError: If max_attempts exceeded with invalid input
    '''
    range_hint = ""
    if min_value is not None and max_value is not None:
        range_hint = f" ({min_value}-{max_value})"
    elif min_value is not None:
        range_hint = f" (min: {min_value})"
    elif max_value is not None:
        range_hint = f" (max: {max_value})"
    
    full_prompt = f"{prompt}{range_hint}: "
    
    for attempt in range(max_attempts):
        try:
            user_input = input(full_prompt).strip()
            
            try:
                value = int(user_input)
            except ValueError:
                remaining = max_attempts - attempt - 1
                if remaining > 0:
                    logger.warning(f'Invalid input "{user_input}". Please enter a valid integer. {remaining} attempts remaining.')
                    continue
                else:
                    logger.error(f'Invalid input "{user_input}". Max attempts reached.')
                    raise ValueError(f"Invalid input after {max_attempts} attempts")
            
            # Validate range
            if min_value is not None and value < min_value:
                remaining = max_attempts - attempt - 1
                if remaining > 0:
                    logger.warning(f'Value {value} is below minimum {min_value}. {remaining} attempts remaining.')
                    continue
                else:
                    logger.error(f'Value {value} is below minimum {min_value}. Max attempts reached.')
                    raise ValueError(f"Invalid input after {max_attempts} attempts")
            
            if max_value is not None and value > max_value:
                remaining = max_attempts - attempt - 1
                if remaining > 0:
                    logger.warning(f'Value {value} exceeds maximum {max_value}. {remaining} attempts remaining.')
                    continue
                else:
                    logger.error(f'Value {value} exceeds maximum {max_value}. Max attempts reached.')
                    raise ValueError(f"Invalid input after {max_attempts} attempts")
            
            logger.debug(f"Valid integer input received: {value}")
            return value
            
        except EOFError:
            logger.error("EOF detected. Unable to read user input.")
            raise ValueError("Unable to read user input")
        except KeyboardInterrupt:
            logger.info("Operation cancelled by user (Ctrl+C)")
            raise
    
    raise ValueError(f"Failed to get valid input after {max_attempts} attempts")


def get_choice_input(prompt: str, choices: dict[str, str], max_attempts: int = 3) -> str:
    '''
    Prompt user to select from a list of choices.
    Args:
        prompt: The message to display to the user
        choices: Dictionary mapping choice keys to display names (e.g., {'1': 'Option A', '2': 'Option B'})
        max_attempts: Maximum number of invalid attempts before raising error
    Returns:
        str: The value (display name) of the selected choice
    Raises:
        ValueError: If max_attempts exceeded with invalid input
    '''
    # Display choices
    print(f"\n{prompt}")
    for key, value in choices.items():
        print(f"  {key} - {value}")
    
    valid_keys = list(choices.keys())
    valid_values_lower = [v.lower() for v in choices.values()]
    
    for attempt in range(max_attempts):
        try:
            user_input = input("\nEnter choice: ").strip()
            
            # Check if input matches a key
            if user_input in valid_keys:
                selected = choices[user_input]
                logger.debug(f"User selected: {selected} (key: {user_input})")
                return selected
            
            # Check if input matches a value (case-insensitive)
            user_input_lower = user_input.lower()
            if user_input_lower in valid_values_lower:
                idx = valid_values_lower.index(user_input_lower)
                selected = list(choices.values())[idx]
                logger.debug(f"User selected: {selected} (name match)")
                return selected
            
            # Invalid input
            remaining = max_attempts - attempt - 1
            valid_options = ', '.join(valid_keys)
            if remaining > 0:
                logger.warning(f'Invalid choice "{user_input}". Please enter one of: {valid_options}. {remaining} attempts remaining.')
            else:
                logger.error(f'Invalid choice "{user_input}". Max attempts reached.')
                raise ValueError(f"Invalid input after {max_attempts} attempts")
                
        except EOFError:
            logger.error("EOF detected. Unable to read user input.")
            raise ValueError("Unable to read user input")
        except KeyboardInterrupt:
            logger.info("Operation cancelled by user (Ctrl+C)")
            raise
    
    raise ValueError(f"Failed to get valid input after {max_attempts} attempts")
