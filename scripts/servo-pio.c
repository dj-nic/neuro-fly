#include <errno.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <piolib.h>

#define MIN_PULSE_US 650
#define MAX_PULSE_US 1090
#define PERIOD_US 20000

/*
 * Keep GPIO18 under PIO control until stdin closes. Each received line sets
 * the next pulse width. EOF and malformed values stop output and release GPIO.
 */
int main(int argc, char **argv)
{
    if (argc != 1) {
        fprintf(stderr, "Usage: %s < commands\n", argv[0]);
        return 2;
    }
    const uint pin = 18;
    PIO pio = pio_open(0);
    if (!pio) return 1;
    pio_select(pio);
    uint clock_hz = clock_get_hz(clk_sys);
    int sm = pio_claim_unused_sm(pio, false);
    if (!clock_hz || sm < 0) {
        pio_close(pio);
        return 1;
    }

    /* Pull both durations while the output is low. A stalled FIFO stays low. */
    const uint16_t instructions[] = {
        pio_encode_pull(false, true),
        pio_encode_mov(pio_x, pio_osr),
        pio_encode_set(pio_pins, 1),
        pio_encode_jmp_x_dec(3),
        pio_encode_set(pio_pins, 0),
        pio_encode_pull(false, true),
        pio_encode_mov(pio_x, pio_osr),
        pio_encode_jmp_x_dec(7),
    };
    const pio_program_t program = {
        .instructions = instructions, .length = 8, .origin = -1
    };
    if (!pio_can_add_program(pio, &program)) {
        pio_sm_unclaim(pio, sm);
        pio_close(pio);
        return 1;
    }
    uint offset = pio_add_program(pio, &program);
    pio_sm_config config = pio_get_default_sm_config();
    sm_config_set_wrap(&config, offset, offset + 7);
    sm_config_set_set_pins(&config, pin, 1);
    sm_config_set_clkdiv(&config, clock_hz / 1000000.0f);
    pio_sm_init(pio, sm, offset, &config);
    pio_sm_exec(pio, sm, pio_encode_set(pio_pins, 0));
    pio_gpio_init(pio, pin);
    pio_sm_set_consecutive_pindirs(pio, sm, pin, 1, true);
    int status = 0;
    if (pio_get_error(pio)) {
        status = 1;
        goto cleanup;
    }
    pio_sm_set_enabled(pio, sm, true);
    puts("READY");
    fflush(stdout);

    char line[64];
    long width = 0;
    for (;;) {
        struct pollfd input = { .fd = 0, .events = POLLIN | POLLHUP };
        int ready = poll(&input, 1, width ? 0 : -1);
        if (ready < 0) {
            if (errno == EINTR) continue;
            status = 1;
            break;
        }
        if (ready && (input.revents & (POLLIN | POLLHUP))) {
            if (!fgets(line, sizeof(line), stdin)) break;
            char *end;
            errno = 0;
            long value = strtol(line, &end, 10);
            if (errno || end == line || strcmp(end, "\n") != 0 ||
                value < MIN_PULSE_US || value > MAX_PULSE_US) {
                fprintf(stderr, "Invalid pulse width\n");
                status = 1;
                break;
            }
            width = value;
            printf("ACCEPTED %ld\n", width);
            fflush(stdout);
        }
        if (width) {
            pio_sm_put_blocking(pio, sm, (uint32_t)(width - 2));
            pio_sm_put_blocking(pio, sm, (uint32_t)(PERIOD_US - width - 6));
            if (pio_get_error(pio)) {
                status = 1;
                break;
            }
        }
    }

cleanup:
    pio_sm_set_enabled(pio, sm, false);
    pio_sm_exec(pio, sm, pio_encode_set(pio_pins, 0));
    pio_sm_set_consecutive_pindirs(pio, sm, pin, 1, false);
    pio_remove_program(pio, &program, offset);
    pio_sm_unclaim(pio, sm);
    if (pio_get_error(pio)) status = 1;
    pio_close(pio);
    return status;
}
