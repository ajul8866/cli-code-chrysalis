"""Interactive refactoring wizard for guided transformations."""

import logging
from typing import List, Optional

from .refactor import Refactor
from .config import Config

log = logging.getLogger(__name__)


class RefactoringWizard:
    """Guides the user through an interactive refactoring session."""

    def __init__(self, config: Config):
        self.config = config
        self.refactor_engine = Refactor(config)

    def _get_user_choice(self, prompt: str, options: List[str]) -> str:
        """Prompts the user to choose from a list of options."""
        # In a real implementation, this would use a library like rich or inquirer
        print(f"\n{prompt}")
        for i, option in enumerate(options):
            print(f"  {i + 1}. {option}")
        while True:
            try:
                choice = int(input("Enter your choice (number): "))
                if 1 <= choice <= len(options):
                    return options[choice - 1]
                else:
                    print("Invalid choice. Please try again.")
            except ValueError:
                print("Invalid input. Please enter a number.")

    def _prompt_for_args(self, transformation: str) -> dict:
        """Collects necessary arguments for a given transformation."""
        args = {}
        if transformation == "rename":
            args["new_name"] = input("Enter the new name: ")
        elif transformation == "extract-method":
            args["method_name"] = input("Enter the new method name: ")
        # Add more prompts for other transformations
        return args

    def run(self) -> None:
        """Starts the interactive refactoring session."""
        print("--- Chrysalis Refactoring Wizard ---")
        target = input("Enter the target for refactoring (e.g., variable name, function): ")
        if not target:
            print("No target specified. Exiting.")
            return

        available_transformations = ["rename", "extract-method"]  # Add more later
        transformation = self._get_user_choice(
            "Choose a refactoring transformation:", available_transformations
        )

        # Collect any necessary parameters from the user
        transformation_args = self._prompt_for_args(transformation)

        print("\n--- Generating Preview ---")
        diff = self.refactor_engine.preview_changes(
            target, transformation, **transformation_args
        )
        print(diff)

        confirm = input("\nDo you want to apply these changes? [y/N]: ")
        if confirm.lower() == "y":
            print("\n--- Executing Refactor ---")
            self.refactor_engine.execute(target, transformation, **transformation_args)
            print("Refactoring complete.")
        else:
            print("Refactoring cancelled.")
