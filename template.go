//go:build ignore

package main

import (
	"fmt"
	"lj/utils"
	"os"
)

func main() {
	input := utils.NewStdinInput()
	fmt.Fprintln(os.Stderr, len(input.LineSlice())) // debug output goes to stderr
	fmt.Println("not implemented")                  // the answer goes to stdout
}
