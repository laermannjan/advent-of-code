-- Run the solution in the current buffer, or the newest one when it is not a solution.
-- From inside the terminal, toggle the command that opened it.
local last = {}
local function aoc_run(input)
	local file = vim.fn.expand("%")
	if vim.bo.buftype ~= "terminal" then
		local target = file:match("20%d%d/day%d%d/[ab]%.%a+$") and file .. " " or ""
		last[input] = "aoc run " .. target .. input
	end
	Snacks.terminal.toggle(last[input] or ("aoc run " .. input), { auto_close = false })
end

vim.keymap.set({ "n", "t", "i", "x" }, "<c-cr>", function()
	aoc_run("")
end, { desc = "AoC run examples" })

vim.keymap.set({ "n", "t", "i", "x" }, "<c-s-cr>", function()
	aoc_run("input")
end, { desc = "AoC run input" })
