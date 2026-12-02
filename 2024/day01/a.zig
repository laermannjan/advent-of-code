const std = @import("std");

fn solve(input: []const u8, allocator: std.mem.Allocator) !u32 {
    var arena = std.heap.ArenaAllocator.init(allocator);
    defer arena.deinit();

    const alloc = arena.allocator();
    var l1: std.ArrayList(i32) = .empty;
    var l2: std.ArrayList(i32) = .empty;

    var lines = std.mem.tokenizeScalar(u8, input, '\n');
    while (lines.next()) |line| {
        var nums = std.mem.tokenizeScalar(u8, line, ' ');
        try l1.append(alloc, try std.fmt.parseUnsigned(i32, nums.next().?, 10));
        try l2.append(alloc, try std.fmt.parseUnsigned(i32, nums.next().?, 10));
    }

    std.mem.sort(i32, l1.items, {}, comptime std.sort.asc(i32));
    std.mem.sort(i32, l2.items, {}, comptime std.sort.asc(i32));

    var sum: u32 = 0;
    for (l1.items, l2.items) |a, b| {
        sum += @abs(a - b);
    }
    return sum;
}

pub fn main(init: std.process.Init) !void {
    var buf: [4096]u8 = undefined;
    var stdin = std.Io.File.stdin().readerStreaming(init.io, &buf);
    const input = try stdin.interface.allocRemaining(init.gpa, .unlimited);
    defer init.gpa.free(input);
    std.debug.print("{d}\n", .{try solve(input, init.gpa)});
}

test "example" {
    const input = @embedFile("example.txt");
    try std.testing.expect(try solve(input, std.heap.page_allocator) == 11);
}
