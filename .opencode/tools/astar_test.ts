import { tool } from "@opencode-ai/plugin"
import { exec } from "child_process"
import { promisify } from "util"

const execAsync = promisify(exec)

export default tool({
  description: "Test a ASTAR workflow",
  args: {
    workflow: tool.schema.number().describe("workflow config file path"),
    test: tool.schema.number().describe("test config file path"),
  },
  async execute(args, context) {
    const script = ".opencode/tools/astar_test.py"
    const { stdout } = await execAsync(`python3 ${script} ${args.workflow} ${args.test}`)
    return stdout.trim()
  },
})