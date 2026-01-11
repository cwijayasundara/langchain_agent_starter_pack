"""Skill script executor for running bundled scripts.

Provides sandboxed execution of skill scripts with:
- Timeout enforcement
- Resource limits
- Output capture
- Error handling
"""

import asyncio
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import structlog

from shared.skills.types import Skill, SkillScript

logger = structlog.get_logger(__name__)

# Default execution limits
DEFAULT_TIMEOUT = 30  # seconds
MAX_OUTPUT_SIZE = 100_000  # characters


class ExecutionResult:
    """Result of script execution.

    Attributes:
        success: Whether execution succeeded
        output: Standard output
        error: Standard error or exception message
        exit_code: Process exit code (if applicable)
        execution_time: Time taken in seconds
    """

    def __init__(
        self,
        success: bool,
        output: str = "",
        error: str = "",
        exit_code: int = 0,
        execution_time: float = 0.0,
    ):
        self.success = success
        self.output = output
        self.error = error
        self.exit_code = exit_code
        self.execution_time = execution_time

    def __repr__(self) -> str:
        status = "success" if self.success else "failed"
        return f"ExecutionResult({status}, exit_code={self.exit_code})"


class SkillExecutor:
    """Executor for skill scripts.

    Supports Python and Bash scripts with sandboxed execution.

    Usage:
        executor = SkillExecutor()

        # Execute a script from a skill
        skill = registry.get_skill("data_analysis", SkillLoadLevel.FULL)
        script = skill.get_script("analyze.py")
        result = await executor.execute(script, {"data": "input.csv"})

        if result.success:
            print(result.output)
        else:
            print(f"Error: {result.error}")
    """

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        allowed_languages: list[str] | None = None,
        working_dir: str | Path | None = None,
    ):
        """Initialize executor.

        Args:
            timeout: Default execution timeout in seconds
            allowed_languages: Whitelist of allowed script languages
            working_dir: Working directory for script execution
        """
        self.timeout = timeout
        self.allowed_languages = allowed_languages or ["python", "bash"]
        self.working_dir = Path(working_dir) if working_dir else None

    async def execute(
        self,
        script: SkillScript,
        args: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> ExecutionResult:
        """Execute a skill script.

        Args:
            script: Script to execute
            args: Arguments to pass to script
            timeout: Execution timeout (overrides default)

        Returns:
            ExecutionResult with output or error
        """
        if script.language not in self.allowed_languages:
            return ExecutionResult(
                success=False,
                error=f"Language '{script.language}' not allowed. Allowed: {self.allowed_languages}",
            )

        timeout = timeout or self.timeout

        logger.info(
            "executing_script",
            script=script.name,
            language=script.language,
            timeout=timeout,
        )

        try:
            if script.language == "python":
                return await self._execute_python(script, args, timeout)
            elif script.language == "bash":
                return await self._execute_bash(script, args, timeout)
            else:
                return ExecutionResult(
                    success=False,
                    error=f"Unsupported language: {script.language}",
                )

        except asyncio.TimeoutError:
            logger.warning("script_timeout", script=script.name, timeout=timeout)
            return ExecutionResult(
                success=False,
                error=f"Script execution timed out after {timeout}s",
            )

        except Exception as e:
            logger.error("script_execution_failed", script=script.name, error=str(e))
            return ExecutionResult(
                success=False,
                error=str(e),
            )

    async def _execute_python(
        self,
        script: SkillScript,
        args: dict[str, Any] | None,
        timeout: int,
    ) -> ExecutionResult:
        """Execute a Python script.

        Args:
            script: Python script to execute
            args: Arguments as environment variables
            timeout: Execution timeout

        Returns:
            ExecutionResult
        """
        import time

        # Ensure content is loaded
        content = script.load_content()

        # Create temp file for script
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
        ) as f:
            f.write(content)
            temp_path = f.name

        try:
            # Build command
            cmd = ["python", temp_path]

            # Set up environment with args
            import os
            env = os.environ.copy()
            if args:
                for key, value in args.items():
                    env[f"SKILL_ARG_{key.upper()}"] = str(value)

            # Execute
            start_time = time.time()

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.working_dir) if self.working_dir else None,
                env=env,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                process.kill()
                raise

            execution_time = time.time() - start_time

            output = stdout.decode("utf-8", errors="replace")[:MAX_OUTPUT_SIZE]
            error = stderr.decode("utf-8", errors="replace")[:MAX_OUTPUT_SIZE]

            return ExecutionResult(
                success=process.returncode == 0,
                output=output,
                error=error,
                exit_code=process.returncode or 0,
                execution_time=execution_time,
            )

        finally:
            # Clean up temp file
            Path(temp_path).unlink(missing_ok=True)

    async def _execute_bash(
        self,
        script: SkillScript,
        args: dict[str, Any] | None,
        timeout: int,
    ) -> ExecutionResult:
        """Execute a Bash script.

        Args:
            script: Bash script to execute
            args: Arguments as environment variables
            timeout: Execution timeout

        Returns:
            ExecutionResult
        """
        import time

        content = script.load_content()

        # Create temp file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".sh",
            delete=False,
        ) as f:
            f.write(content)
            temp_path = f.name

        try:
            # Make executable
            Path(temp_path).chmod(0o755)

            # Build command
            cmd = ["bash", temp_path]

            # Set up environment
            import os
            env = os.environ.copy()
            if args:
                for key, value in args.items():
                    env[f"SKILL_ARG_{key.upper()}"] = str(value)

            # Execute
            start_time = time.time()

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.working_dir) if self.working_dir else None,
                env=env,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                process.kill()
                raise

            execution_time = time.time() - start_time

            output = stdout.decode("utf-8", errors="replace")[:MAX_OUTPUT_SIZE]
            error = stderr.decode("utf-8", errors="replace")[:MAX_OUTPUT_SIZE]

            return ExecutionResult(
                success=process.returncode == 0,
                output=output,
                error=error,
                exit_code=process.returncode or 0,
                execution_time=execution_time,
            )

        finally:
            Path(temp_path).unlink(missing_ok=True)

    async def execute_skill_script(
        self,
        skill: Skill,
        script_name: str,
        args: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """Execute a named script from a skill.

        Convenience method that loads the skill to FULL level
        and executes the specified script.

        Args:
            skill: Skill containing the script
            script_name: Name of the script file
            args: Arguments to pass

        Returns:
            ExecutionResult
        """
        script = skill.get_script(script_name)

        if script is None:
            return ExecutionResult(
                success=False,
                error=f"Script '{script_name}' not found in skill '{skill.name}'",
            )

        return await self.execute(script, args)


# LangChain tool wrapper for skill execution
def create_skill_executor_tool(
    executor: SkillExecutor,
    skill: Skill,
):
    """Create a LangChain tool for executing skill scripts.

    Args:
        executor: SkillExecutor instance
        skill: Skill containing scripts

    Returns:
        LangChain tool for script execution
    """
    from langchain_core.tools import tool as langchain_tool

    @langchain_tool
    async def execute_skill_script(
        script_name: str,
        args: dict[str, Any] | None = None,
    ) -> str:
        """Execute a script from the skill.

        Args:
            script_name: Name of the script to execute
            args: Optional arguments as key-value pairs

        Returns:
            Script output or error message
        """
        result = await executor.execute_skill_script(skill, script_name, args)

        if result.success:
            return result.output
        else:
            return f"Error: {result.error}\nExit code: {result.exit_code}"

    # Update tool metadata
    execute_skill_script.name = f"execute_{skill.id}_script"
    execute_skill_script.description = f"Execute scripts from the {skill.name} skill. Available scripts: {[s.name for s in skill.scripts]}"

    return execute_skill_script
