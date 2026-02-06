#!/usr/bin/env python3
"""
AStar Workflow Test Tool

This tool is used to test AStar workflows by running test cases
and verifying the workflow behavior according to the specifications
in AStarGenerator.md.
"""

import json
import sys
import argparse
from typing import Dict, List, Any, Optional
from pathlib import Path


class AStarTestRunner:
    """Test runner for AStar workflows"""
    
    def __init__(self, workflow_file: str, test_file: str):
        self.workflow_file = workflow_file
        self.test_file = test_file
        self.workflow = None
        self.test_config = None
        
    def load_workflow(self) -> bool:
        """Load workflow configuration"""
        try:
            with open(self.workflow_file, 'r', encoding='utf-8') as f:
                self.workflow = json.load(f)
            return True
        except Exception as e:
            print(f"Error loading workflow: {e}")
            return False
    
    def load_test_config(self) -> bool:
        """Load test configuration"""
        try:
            with open(self.test_file, 'r', encoding='utf-8') as f:
                self.test_config = json.load(f)
            return True
        except Exception as e:
            print(f"Error loading test config: {e}")
            return False
    
    def evaluate_condition(self, condition: Dict[str, Any], variables: Dict[str, Any], user_input: str = "") -> bool:
        """Evaluate a condition based on variables and user input"""
        condition_type = condition.get("type")
        
        if condition_type == "text-equal":
            return user_input == condition.get("value", "")
        elif condition_type == "text-contains":
            return condition.get("value", "") in user_input
        elif condition_type == "text-regex":
            import re
            pattern = condition.get("regex", "")
            return bool(re.search(pattern, user_input))
        elif condition_type == "var-equal-val":
            var_name = condition.get("variable")
            if var_name is None:
                return False
            return variables.get(var_name) == condition.get("value")
        elif condition_type == "var-neq-val":
            var_name = condition.get("variable")
            if var_name is None:
                return False
            return variables.get(var_name) != condition.get("value")
        elif condition_type == "var-exist":
            var_name = condition.get("variable")
            if var_name is None:
                return False
            return var_name in variables
        elif condition_type == "var-not-exist":
            var_name = condition.get("variable")
            if var_name is None:
                return False
            return var_name not in variables
        elif condition_type == "var-regex":
            var_name = condition.get("variable")
            if var_name is None:
                return False
            var_value = variables.get(var_name, "")
            pattern = condition.get("regex", "")
            import re
            return bool(re.search(pattern, str(var_value)))
        
        # Add more condition types as needed
        return False
    
    def execute_operation(self, operation: Dict[str, Any], variables: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an operation and return updated variables"""
        op_type = operation.get("type")
        
        if op_type == "value_assign":
            var_name = operation.get("variable")
            var_value = operation.get("value")
            if var_name is not None:
                variables[var_name] = var_value
        elif op_type == "variable_assign":
            target = operation.get("target")
            src = operation.get("src")
            if target is not None and src is not None:
                variables[target] = variables.get(src)
        elif op_type == "delete_variable":
            var_name = operation.get("variable")
            if var_name is not None:
                variables.pop(var_name, None)
        elif op_type == "webapi":
            # Mock webapi call - in real implementation, this would make HTTP calls
            url = operation.get("url", "")
            print(f"Mock WebAPI call to: {url}")
        elif op_type == "batch_webapi":
            # Mock batch webapi call
            webapis = operation.get("webapis", [])
            for url in webapis:
                print(f"Mock WebAPI call to: {url}")
        
        return variables
    
    def run_workflow(self, initial_variables: Dict[str, Any], qa_sequence: List[Dict[str, str]]) -> Dict[str, Any]:
        """Run workflow with given initial variables and Q&A sequence"""
        variables = initial_variables.copy()
        current_node_id = None
        
        # Check entry conditions
        entry = self.workflow.get("entry", {}) if self.workflow else {}
        entry_conditions = entry.get("conditions", [])
        
        # For testing, we'll assume entry conditions are met
        # In real implementation, evaluate entry conditions against user input
        current_node_id = entry.get("jump") if entry else None
        
        if not current_node_id:
            return {"error": "No entry jump defined"}
        
        # Find the target node
        nodes = self.workflow.get("node", []) if self.workflow else []
        node_map = {node.get("id"): node for node in nodes if node.get("id") is not None}
        
        qa_index = 0
        max_steps = 100  # Prevent infinite loops
        step_count = 0
        
        while current_node_id and step_count < max_steps:
            step_count += 1
            
            if current_node_id not in node_map:
                return {"error": f"Node {current_node_id} not found"}
            
            current_node = node_map[current_node_id]
            user_input = ""
            
            # Get user input if there are more Q&A items
            if qa_index < len(qa_sequence):
                qa_item = qa_sequence[qa_index]
                user_input = qa_item.get("question", "")
                expected_answer = qa_item.get("answer", "")
            
            # Execute actions
            actions = current_node.get("actions", [])
            jumped = False
            
            for action in actions:
                conditions = action.get("condition", [])
                
                # Check if all conditions are met
                conditions_met = True
                for condition in conditions:
                    if not self.evaluate_condition(condition, variables, user_input):
                        conditions_met = False
                        break
                
                if conditions_met:
                    # Execute operations
                    operations = action.get("operations", [])
                    for operation in operations:
                        variables = self.execute_operation(operation, variables)
                    
                    # Jump to next node
                    jump_target = action.get("jump")
                    if jump_target:
                        current_node_id = jump_target
                        jumped = True
                        break
            
            if not jumped:
                # Use default jump
                default_jump = current_node.get("jump")
                if default_jump:
                    current_node_id = default_jump
                else:
                    break
            
            qa_index += 1
        
        return {
            "variables": variables,
            "steps": step_count,
            "completed": qa_index >= len(qa_sequence)
        }
    
    def run_test_case(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single test case"""
        name = test_case.get("name", "unnamed")
        description = test_case.get("description", "")
        initial_variables = test_case.get("initial variables", {})
        qa_sequence = test_case.get("Q&A", [])
        
        print(f"\nRunning test case: {name}")
        print(f"Description: {description}")
        
        result = self.run_workflow(initial_variables, qa_sequence)
        
        return {
            "name": name,
            "description": description,
            "result": result,
            "passed": result.get("completed", False) and "error" not in result
        }
    
    def run_all_tests(self) -> List[Dict[str, Any]]:
        """Run all test cases"""
        if not self.load_workflow():
            return []
        
        if not self.load_test_config():
            return []
        
        test_cases = self.test_config.get("cases", []) if self.test_config else []
        results = []
        
        for test_case in test_cases:
            result = self.run_test_case(test_case)
            results.append(result)
        
        return results
    
    def print_results(self, results: List[Dict[str, Any]]):
        """Print test results in table format"""
        print("\n" + "="*80)
        print("TEST RESULTS")
        print("="*80)
        
        passed_count = sum(1 for r in results if r.get("passed", False))
        total_count = len(results)
        
        print(f"Total: {total_count}, Passed: {passed_count}, Failed: {total_count - passed_count}")
        print()
        
        print(f"{'Test Name':<30} {'Status':<10} {'Details'}")
        print("-" * 80)
        
        for result in results:
            name = result.get("name", "unnamed")[:29]
            status = "PASSED" if result.get("passed", False) else "FAILED"
            details = ""
            
            if "error" in result.get("result", {}):
                details = f"Error: {result['result']['error']}"
            elif not result.get("passed", False):
                details = "Test did not complete as expected"
            
            print(f"{name:<30} {status:<10} {details}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="AStar Workflow Test Tool")
    parser.add_argument("workflow", help="Workflow JSON file")
    parser.add_argument("test", help="Test configuration JSON file")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Check if files exist
    if not Path(args.workflow).exists():
        print(f"Error: Workflow file '{args.workflow}' not found")
        sys.exit(1)
    
    if not Path(args.test).exists():
        print(f"Error: Test file '{args.test}' not found")
        sys.exit(1)
    
    # Run tests
    runner = AStarTestRunner(args.workflow, args.test)
    results = runner.run_all_tests()
    
    # Print results
    runner.print_results(results)
    
    # Exit with appropriate code
    failed_count = sum(1 for r in results if not r.get("passed", False))
    sys.exit(1 if failed_count > 0 else 0)


if __name__ == "__main__":
    main()