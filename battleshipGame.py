# importing libraries
import socket
import json     # convert objects to string format to be sent over network
import random

# constant for the board size
BOARD_SIZE = 10

# dicitonary for battleship ships
SHIPS = {
    "Carrier": 5,
    "Battleship": 4,
    "Cruiser": 3,
    "Submarine": 3,
    "Destroyer": 2
}

# main method
def main():
    # printing the UI for starting the game
    print("+--------------------------+")
    print("|  Battleship Game TEJ4M1  |")
    print("+--------------------------+")
    print("|     Selection A Role     |")
    print("| (1) Host                 |")
    print("| (2) Client               |")
    print("+--------------------------+")

    # prompting for user input
    userInput = input("| Selection: ")

    # checking their input
    if userInput == "1":
        # playing as a host
        playAsHost()
    elif userInput == "2":
        # playing as a client
        playAsClient()
    else:
        # printing error message if they don't select either
        print("| Invalid selection.")

# playAsHost
# no parameters
# no return type
# simulates the game through the host end
def playAsHost():
    # prompting for client port
    port = int(input("| Client Port: "))

    # connecting to the client over the network
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("0.0.0.0", port))
    server.listen(1)
    
    # forming connection and printing success
    print("| Host waiting for client...")
    conn, addr = server.accept()
    print("| Connected by", addr) 

    # creating the board for the host and a version that
    # tracks the clients board 
    hostBoard = createBoard()
    setupShips(hostBoard)
    hostTracking = createBoard()

    # calling a method to send instructions 
    # for the client to now set up their ships
    sendData(conn, {
        "type": "place ships"
    })

    # receiving the client board to keep track of the game
    clientBoard = receiveData(conn)["board"]

    # randomizing who starts first
    turn = random.choice([1,2])

    # printing the start of the game
    print("\n| Game starting...")
    print("| Player", turn, "goes first.\n")

    # sending the client the instructions on whos starting
    sendData(conn, {
        "type": "start",
        "turn": turn        # 1 for host, 2 for client
    })

    # looping repeatedly while running
    while True:
        # checking whos turn it is
        if turn == 1:               # host turn
            # printing the host's board
            print("\nYour Board:")
            printBoard(hostBoard)

            # printing what they know about the client's board
            print("\nOpponent's Board:")
            printBoard(hostTracking)

            # looping repeatedly while running
            while True:
                # prompting for input on which coordinate to attack
                attack = input("\nAttack coordinates: ").upper()

                # checking whether their input is a valid coordinate
                while not validCoordinate(attack):
                    # if not, prompting them to try again
                    attack = input("Invalid coordinate. Try again: ").upper()
                    
                # calling a method to convert the attack coordinates into two integers for row and column
                # making it easier to access a 2d array-like board
                row, col = coordToIndex(attack)

                # processing the attack on the client's board 
                # and storing the result
                result = processAttack(clientBoard, row, col)

                # checking the results
                if result == "HIT":
                    # if hit, update the tracking board to show a hit X
                    hostTracking[row][col] = "X"
                elif result == "MISS":
                    # if missed, update the tracking board to show a miss O
                    hostTracking[row][col] = "O"
                elif result == "ATTACKED":
                    # if already attacked, print that the square was already attacked and continue
                    print("Coordinate already attacked.")
                    continue

                break

            # print the results of the attack
            print("Results:", result)

            # sending the client the results of the attack
            sendData(conn, {
                "type": "move",     # instructions to make a move
                "coord": attack,    # the coordinate attacked
                "result": result    # the results of the attack
            })

            # testing whether the client's board has already fully sunken
            if allSunk(clientBoard):
                # printing a winning message
                print("\nYou Win")

                # sending the client the information that the host already won
                sendData(conn, {
                    "type": "game over",
                    "winner": "Host"
                })
                break
            
            turn = 2

        else:
            # if it is the client's turn
            print("\nClient's turn")

            # receiving the client's move
            move = receiveData(conn)

            # if the client has not yet told them to move, skipping on
            if move["type"] == "move":
                # tracking the coordinate the client attacked
                attack = move["coord"]
                row, col = coordToIndex(attack)

                # processing and recording the result of the attack on the board
                result = processAttack(hostBoard, row, col)

                # printing the client's attack and its results
                print(f"\nClient attacked {attack}")
                print("Result: ", result)

                # sending the results of the attack to the client
                sendData(conn, {
                    "type": "attack result",        # the results of the attack on the host
                    "coord": attack,                # the coordinate attacked
                    "result": result                # the results
                })

                # checking whether all the board has been sunk
                if allSunk(hostBoard):
                    # if so, printing the loss
                    print("\nYou lost")

                    # sending the information of the loss to the client
                    sendData(conn, {
                        "type": "game over",       # the game is over
                        "winner": "Client"         # the winner is the client
                    })

                    break
                else:
                    turn = 1

    # closing everything
    conn.close()
    server.close()

# playAsClient
# no parameters
# could return early if connection with host fails
# simulates the battleship game from the client end
def playAsClient():
    # prompting for the host ip and port
    ip = input("| Host IP: ")
    port = int(input("| Port: "))
    
    # attempting to connect with the host
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect((ip, port))
    except:
        # if failed, print and return
        print("| Connection to Host Failed.")
        return

    # printing if it connected
    print("| Connected")

    # recording a message that the host sends
    message = receiveData(client)

    # if the host is telling them to place their ships
    if message["type"] == "place ships":
        # creating their board and setting up the ships
        clientBoard = createBoard()
        setupShips(clientBoard)
        # also creating a board to keep track of the host visually
        clientTracking = createBoard()
        
        # sending data of the board to the host
        sendData(client, {
            "board": clientBoard
        })

    # receiving data from the host
    message = receiveData(client)

    # checking what kind of message it is
    if message["type"] == "start":
        # if a start, storing whether or not the turn starts as the client (2)
        myTurn = (message["turn"] == 2)

        # checking if it is the client's turn
        if myTurn:
            # if so, prompting for a coordinate to attack
            attack = input("Your attack: ").upper()

            # looping and checking until they enter a valid coordinate
            while not validCoordinate(attack):
                # prompting again
                attack = input("Invalid. Try again: ").upper()

            # sending data to the host
            sendData(client, {
                "type": "move",     # telling them to move
                "coord": attack     # the coordinates being attacked
            })

    # looping reapeatedly while running
    while True:
        # receiving data from the host
        data = receiveData(client)

        # checking what kind of message the host has sent
        if data["type"] == "move":
            # if a move:

            # calling the method to convert the coordinates into two digits
            row, col = coordToIndex(data["coord"])

            # checking the results of the move
            if data["result"] == "HIT":
                # marking the coordinate on the copy of the host board as hit
                clientBoard[row][col] = "X"
            elif data["result"] == "MISS":
                # marking the coordinate on the copy of the host board as missed
                clientBoard[row][col] = "O"
            
            # printing where the host has attacked and the results
            print(f"\nHost attacked {data['coord']}")
            print("Result:", data['result'])

            # printing the client board
            print("\nYour Board:")
            printBoard(clientBoard)

            # also printing what is known about the host board from the client end
            print("\nOpponent's Board:")
            printBoard(clientTracking)

            # prompting for the next attack
            attack = input("\nYour attack: ").upper()

            # looping and checking until the user enters a valid coordinate
            while not validCoordinate(attack):
                # prompting
                attack = input("Invalid. Try again: ").upper()

            # sending data to the host
            sendData(client, {
                "type": "move",     # telling them to move
                "coord": attack     # the coordinates attacked
            })
        
        elif data["type"] == "attack result":
            # if the message is the results of an attack previously sent by the client (us):

            # printing the results of the attack
            print (f"\nAttack {data['coord']}: {data['result']}")

            # calling the method to convert the coordinate to two integers
            row, col = coordToIndex(data["coord"])

            # marking the results
            if data["result"] == "HIT":
                # if a hit, mark as X on the copy of the host board
                clientTracking[row][col] = "X"
            elif data["result"] == "MISS":
                # if a miss, mark as O on the copy of the host board
                clientTracking[row][col] = "O"

        elif data["type"] == "game over":
            # if the message was telling the client that the game is over:

            # printing that the game has ended and printing the winner
            print("\nGame over")
            print("Winner:", data["winner"])
            break
            
    # closing everything
    client.close()

# sendData
# sock - the socket, data - the data being sent
# no return
# this method sends data from one terminal to another
def sendData(sock, data):
    message = json.dumps(data)
    sock.sendall(message.encode())

# receiveData
# sock - the socket
# json.loads(data) --> translate data into object again
# this method convers data received into something else
def receiveData(sock):
    data = sock.recv(1024).decode()

    return json.loads(data)

# createBoard
# no parameters
# returns a 2D list representing the gameboard
def createBoard():
    return [["-" for i in range (BOARD_SIZE)] for j in range(BOARD_SIZE)]

# printBoard
# board, hideShips = False:
def printBoard(board, hideShips = False):
    print("+-------------------------+")
    print("|    1 2 3 4 5 6 7 8 9 10 |")
    
    # printing all the rows
    for i in range(BOARD_SIZE):
        # starting with the letter
        # with 65 being A
        rowLetter = chr(65 + i)

        # printing the start of the row (just the letter)
        print(f"| {rowLetter} ", end = "")

        # looping for all columns
        for j in range(BOARD_SIZE):
            # setting the cell
            cell = board[i][j]
            
            # if the cell is a ship, replacing it with "-" to hide the ships
            if hideShips and cell == "S":
                cell = "-"
            
            # realigning the cell with a space of 2 without making a new line
            # to make the board more uniform (right-aligned)
            print(f"{cell:>2}", end = "")

        # printing the end of the row
        print("  |")
    
    # bottom of the board
    print("+-------------------------+")

# validCoordinate
# coord - the coordinate being attempted
# returns whether the coordinate is valid
# this method determiens whether the coordinate being tested
# is a valid cell to place a ship
def validCoordinate(coord):
    # changes the letter to capital and removes any excess characters
    coord = coord.upper().strip()

    # if it contains more than just a letter and a number, invalid
    if len(coord) < 2:
        return False
    
    # taking the row (letter)
    row = coord[0]

    # if it is not within A to J, invalid
    if row < "A" or row > "J":
        return False

    # trying to read in the column (number) from back of the array
    try:
        col = int(coord[1:])
    except:
        # if fails, invalid
        return False
    
    # returns true only if it's from 1 to 10
    return 1 <= col <= 10

# coordToIndex(coord)
# coord - the coordinate attempted
# returns row and column (2 integers)
# this method converts a coordinate to its row and column to make the board easier to access
def coordToIndex(coord):
    # converting to uppercase
    coord = coord.upper()

    # converting the row letter to a number 
    # and the column number to its array number (0-indexed)
    row = ord(coord[0]) - 65
    col = int(coord[1:]) - 1

    return row, col

# canPlaceShip
# board - the game board, row - row, col - column, size - size of the ship, direction - the direction H/V
# this method determiens whether a ship of its size can be placed at the specified cell
def canPlaceShip(board, row, col, size, direction):
    # converting direction to uppercase
    direction = direction.upper()

    # testing if horizontal, vertical, or none
    if direction == "H":
        # if horizontal:

        # check if adding its full size would exceed board limitations
        if col + size > BOARD_SIZE:
            # if so, invalid
            return False
        # checking all needed cells across columns
        for i in range(size):
            if board[row][col + i] == "S":
                # if taken already, invalid placement
                return False
    elif direction == "V":
        # if vertical:

        # check if adding its full size would exceed board limitations
        if row + size > BOARD_SIZE:
            # if so, invalid
            return False
        # checking all needed cells across rows
        for i in range(size):
            if board[row + i][col] == "S":
                # if taken already, invalid placement
                return False
    else:
        # if none, false, invalid entry
        return False

    # if made it through, return true, valid
    return True

# placeShip
# board - the playing board, row - row, col - column, size - size of ship, direction - H/V
# this method places the ship down on the board
def placeShip(board, row, col, size, direction):
    # checking if horizontal or vertical
    if direction == "H":
        # if horizontal:

        # change all needed cells across columns to S for ship in place
        for i in range(size):
            board[row][col + i] = "S"
    else:
        # if vertical:

        # change all needed cells across rows to S for ship in place
        for i in range(size):
            board[row + i][col] = "S"

# setupShips
# board - the playing board
# this method prompts the user to setup ships on its board
def setupShips(board):
    # printing the start
    print("\nPlace ships\n")

    # for each ship with its size within the SHIPS dictionary
    for shipName, size in SHIPS.items():

        # looping repeatedly
        while True:
            # printing the board out
            printBoard(board)

            # telling the user which ship to place, and its size
            print(f"\n{shipName} ({size})")

            # prompting for the coordinate to start at and making it uppercase
            coord = input("Starting coordinate: ").upper()

            # looping and checking until they give a valid entry
            while not validCoordinate(coord):
                # prompting for new input
                print("Invalid coordinate.")
                coord = input("Starting coordinate: ").upper()

            # asking for the direction and changing to uppercase
            direction = input("Direction (H or V): ").upper()
            
            # converting the coordates into row and column (ints)
            row, col = coordToIndex(coord)

            # if the ship cannot be placed
            if not canPlaceShip(board, row, col, size, direction):
                # print and just continue
                print("Invalid placement");
                continue
                
            # place the ship down
            placeShip(board, row, col, size, direction)

            # breaking out
            break
            
# processAttack
# board - the playing board, row - row, col - column
# returns a string representing the action that occured
# thi smethod processes an attack and returns what happened
def processAttack(board, row, col):
    if board[row][col] == "X" or board[row][col] == "O":
        # if the spot is X or O already, they were already hit or missed, so return to ATTACKED
        # indicating that spot was already attacked
        return "ATTACKED"
    elif board[row][col] == "S":
        # if the spot is a ship, return that the user hit it and change it to an X for hit
        board[row][col] = "X"
        return "HIT"
    else:
        # if nothing there, change it to a miss and return that
        board[row][col] = "O"
    return "MISS"

# allSunk
# board - the playing board
# return whether the entire board of ships has been sunken
# this method determines whether the board has already been completely finished off
def allSunk(board):
    # checking all the rows
    for row in board:
       # if there is any S for ships left in the row
        if "S" in row:
            # then not all have been sunken, so return false
            return False
    
    # otherwise true
    return True

# if the file is being run, start the main method instead of doing nothing
if __name__ == "__main__":
    main()