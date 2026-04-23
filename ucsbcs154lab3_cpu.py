import pyrtl

# ucsbcs154lab3
# All Rights Reserved
# Copyright (c) 2023 Regents of the University of California
# Distribution Prohibited

# Initialize your memblocks here: 

i_mem = pyrtl.MemBlock(bitwidth=32, addrwidth=32)
d_mem = pyrtl.MemBlock(bitwidth=32, addrwidth=32, asynchronous=True)
rf    = pyrtl.MemBlock(bitwidth=32, addrwidth=5, asynchronous=True, max_read_ports=4)

pc = pyrtl.Register(bitwidth=32, name='pc')

# When working on large designs, such as this CPU implementation, it is
# useful to partition your design into smaller, reusable, hardware
# blocks. We have indicated where you should put different hardware blocks 
# to help you get write your CPU design. You have already worked on some 
# parts of this logic in prior labs, like the decoder and alu.

## DECODER
instr = pyrtl.WireVector(32, 'instr')

op = pyrtl.WireVector(bitwidth=6, name='op')
rs = pyrtl.WireVector(bitwidth=5, name='rs')
rt = pyrtl.WireVector(bitwidth=5, name='rt')
rd = pyrtl.WireVector(bitwidth=5, name='rd')
sh = pyrtl.WireVector(bitwidth=5, name='sh')
funct = pyrtl.WireVector(bitwidth=6, name='funct')
imm = pyrtl.WireVector(bitwidth=16, name='imm')
addr = pyrtl.WireVector(bitwidth=26, name='addr')


instr <<= i_mem[pc]

op <<= instr[26:32]
rs <<= instr[21:26]
rt <<= instr[16:21]
rd <<= instr[11:16]
sh <<= instr[6:11]
funct <<= instr[0:6]
imm <<= instr[0:16]
addr <<= instr[0:26]

## CONTROLLER
# define control signals for the following instructions
# add, and, addi, lui, ori, slt, lw, sw, beq
ctrl = pyrtl.WireVector(bitwidth=10, name='control')
with pyrtl.conditional_assignment:
    # R type instructions
    with op == 0:
        with funct == 0x20: # add
            ctrl |= 0b1010000000
        with funct == 0x24: # and
            ctrl |= 0b1010000001
        with funct == 0x2a: # slt
            ctrl |= 0b1010000100
    # I type instructions
    with op == 0x8: # addi
        ctrl |= 0b0010100000
    with op == 0xf: # lui
        ctrl |= 0b0011000010
    with op == 0xd:  # ori
        ctrl |= 0b0011000011
    with op == 0x23: # lw
        ctrl |= 0b0010101000
    with op == 0x2b: # sw
        ctrl |= 0b0000110000
    with op == 0x4: # beq
        ctrl |= 0b0100000101
        
ctrl_alu_op = pyrtl.WireVector(3, 'ctrl_alu_op') 
ctrl_mem_to_reg = pyrtl.WireVector(1, 'ctrl_mem_to_reg')
ctrl_mem_write = pyrtl.WireVector(1, 'ctrl_mem_write')
ctrl_alu_src = pyrtl.WireVector(2, 'ctrl_alu_src')
ctrl_reg_write = pyrtl.WireVector(1, 'ctrl_reg_write')
ctrl_branch = pyrtl.WireVector(1, 'ctrl_branch')
ctrl_reg_dst = pyrtl.WireVector(1, 'ctrl_reg_dst')

ctrl_alu_op <<= ctrl[0:3]
ctrl_mem_to_reg <<= ctrl[3]
ctrl_mem_write <<= ctrl[4]
ctrl_alu_src <<= ctrl[5:7]
ctrl_reg_write <<= ctrl[7]
ctrl_branch <<= ctrl[8]
ctrl_reg_dst <<= ctrl[9]

## WRITE REGISTER mux
# create the mux to choose among rd and rt for the write register
write_reg = pyrtl.select(ctrl_reg_dst, rd, rt)

## READ REGISTER VALUES from the register file
# read the values of rs and rt registers from the register file
rs_data = rf[rs]
rt_data = rf[rt]

## ALU INPUTS
# define the ALU inputs after reading values of rs and rt registers from
# the register file
alu_in_0 = rs_data
alu_in_1 = pyrtl.mux(ctrl_alu_src, rt_data, imm.sign_extended(32), imm.zero_extended(32), pyrtl.Const(0))

## FIND ALU OUTPUT
# find what the ALU outputs are for the following instructions:
# add, and, addi, lui, ori, slt, lw, sw, beq
# Hint: you want to find both ALU result and zero. Refer the figure in the
# lab document
alu_result = pyrtl.WireVector(32, 'alu_result')
with pyrtl.conditional_assignment:
    with ctrl_alu_op == 0:
        alu_result |= alu_in_0 + alu_in_1
    with ctrl_alu_op == 1:
        alu_result |= alu_in_0 & alu_in_1
    with ctrl_alu_op == 2:
        alu_result |= pyrtl.shift_left_logical(alu_in_1, 16)
    with ctrl_alu_op == 3:
        alu_result |= alu_in_0 | alu_in_1
    with ctrl_alu_op == 4:
        alu_result |= pyrtl.signed_lt(alu_in_0, alu_in_1)
    with ctrl_alu_op == 5:
        alu_result |= alu_in_0 - alu_in_1

zero = alu_result == 0

## DATA MEMORY WRITE
# perform the write operation in the data memory. Think about which 
# instructions will need to write to the data memory
d_mem[alu_result] <<= pyrtl.MemBlock.EnabledWrite(rt_data, enable=ctrl_mem_write)

## REGISTER WRITEBACK
# Create the mux to select between ALU result and data memory read.
# Writeback the selected value to the register file in the 
# appropriate write register 
reg_write_data = pyrtl.select(ctrl_mem_to_reg, d_mem[alu_result], alu_result)
rf[write_reg] <<= pyrtl.MemBlock.EnabledWrite(reg_write_data, enable=ctrl_reg_write)

## PC UPDATE
# finally update the program counter. Pay special attention when updating 
# the PC in the case of a branch instruction. 
pc.next <<= pyrtl.select(zero & ctrl_branch, pc + 1 + imm.sign_extended(32), pc + 1)

if __name__ == '__main__':

    """

    Here is how you can test your code.
    This is very similar to how the autograder will test your code too.

    1. Write a MIPS program. It can do anything as long as it tests the
       instructions you want to test.

    2. Assemble your MIPS program to convert it to machine code. Save
       this machine code to the "i_mem_init.txt" file. You can use the 
       "mips_to_hex.sh" file provided to assemble your MIPS program to 
       corresponding hexadecimal instructions.  
       You do NOT want to use QtSPIM for this because QtSPIM sometimes
       assembles with errors. Another assembler you can use is the following:

       https://alanhogan.com/asu/assembler.php

    3. Initialize your i_mem (instruction memory).

    4. Run your simulation for N cycles. Your program may run for an unknown
       number of cycles, so you may want to pick a large number for N so you
       can be sure that all instructions of the program are executed.

    5. Test the values in the register file and memory to make sure they are
       what you expect them to be.

    6. (Optional) Debug. If your code didn't produce the values you thought
       they should, then you may want to call sim.render_trace() on a small
       number of cycles to see what's wrong. You can also inspect the memory
       and register file after every cycle if you wish.

    Some debugging tips:

        - Make sure your assembly program does what you think it does! You
          might want to run it in a simulator somewhere else (SPIM, etc)
          before debugging your PyRTL code.

        - Test incrementally. If your code doesn't work on the first try,
          test each instruction one at a time.

        - Make use of the render_trace() functionality. You can use this to
          print all named wires and registers, which is extremely helpful
          for knowing when values are wrong.

        - Test only a few cycles at a time. This way, you don't have a huge
          500 cycle trace to go through!

    """

    # Start a simulation trace
    sim_trace = pyrtl.SimulationTrace()

    # Initialize the i_mem with your instructions.
    i_mem_init = {}
    with open('i_mem_init.txt', 'r') as fin:
        i = 0
        for line in fin.readlines():
            i_mem_init[i] = int(line, 16)
            i += 1

    sim = pyrtl.Simulation(tracer=sim_trace, memory_value_map={
        i_mem : i_mem_init
    })

    # Run for an arbitrarily large number of cycles.
    for cycle in range(500):
        # print(f"-- cycle {cycle} --")
        # print(disassemble_mips(sim.inspect("instr")))
        # print("alu result:", sim.inspect("alu_result"))
        # print("mem:", sim.inspect_mem(d_mem))
        # print("rf:", sim.inspect_mem(rf))
        # print("")
        sim.step({})

    # Use render_trace() to debug if your code doesn't work.
    # sim_trace.render_trace()

    # You can also print out the register file or memory like so if you want to debug:
    # print(sim.inspect_mem(d_mem))
    # print(sim.inspect_mem(rf))

    # Perform some sanity checks to see if your program worked correctly
    assert(sim.inspect_mem(d_mem)[0] == 10)
    assert(sim.inspect_mem(rf)[8] == 10)    # $v0 = rf[8]
    print('Passed!')
