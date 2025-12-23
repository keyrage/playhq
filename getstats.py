#!/playhq/bin/python
import curl_cffi
import json
import pandas as pd
import sys
import pyarrow
import getopt
#import termplotlib as tpl
#import numpy as np

def print_analysis(title,results):
    print(" ")
    print(title + ": ") #This gets the row with the lowest value
    for result in results:
        print("     " + result[0] + " - " + result [1])

def get_fixtures(url,headers,impersonation,ourteam):
    ourfixtures= {'operationName': 'teamFixture','query': 'query teamFixture($teamID: ID!) {   discoverTeam(teamID: $teamID) {     id     name     season {       id       name            }     grade {       id       name            }     }   discoverTeamFixture(teamID: $teamID) {     id     name     isStale     provisionalDates     grade {              name            season {                name         competition {                    name           organisation {                       name                        }           type                    }                }       hideScores            }     fixture {       ...RoundFixtureFragment            }        }   tenantConfiguration {     label     gradeTypes {       value       isAllPlay       features {         hasRounds         hasSeasonStats         hasCareerStats         hasGameStats         hasFixture         hasLadder                }            }        } }  fragment RoundFixtureFragment on DiscoverRoundFixture {   byes {     ...RoundFixtureDiscoverTeamFragment        }   games {     id     alias     pool {       id       name            }     away {       ...RoundFixtureTeamFragment            }     home {       ...RoundFixtureTeamFragment            }     result {       winner {         name         value                }       outcome {         name         value                }       home {         outcome {           name           value                    }         statistics {           count           type {             value                        }                    }         periods {           period {             label             value                        }           type           closureStatus           statistics {             count             type {               label               value                            }                        }                    }         gameOutcomeDescription                }       away {         outcome {           name           value                    }         statistics {           count           type {             value                        }                    }         periods {           period {             label             value                        }           type           closureStatus           statistics {             count             type {               label               value                            }                        }                    }                }            }     status {       name       value            }     date     dates     allocation {       time       dateTimeList {         date         time                }       court {         id         name         abbreviatedName         latitude         longitude         venue {           id           name           abbreviatedName           latitude           longitude           address           suburb           state           postcode           country                    }                }            }     isStale     gameType {       name       value       eScoringSettings {         dismissalsPerBatter         legalBallsPerOver                }            }        }    }  fragment RoundFixtureDiscoverTeamFragment on DiscoverTeam {   id   name   logo {     sizes {       url       dimensions {         width         height                }            }        }   season {     id     name     competition {       id       name            }        }   organisation {     id     name     type        }    }  fragment RoundFixtureTeamFragment on DiscoverPossibleTeam {   ... on ProvisionalTeam {     name     pool {       id       name            }        }   ...RoundFixtureDiscoverTeamFragment    } ','variables': {'teamID': ourteam}}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourfixtures)
    return r.json()

def get_team(url,headers,impersonation):
    # 2024 - 10812031
    # 2025 - fa4b9fc7
    ourteams={"operationName":"discoverOrganisationTeams","variables":{"seasonCode":"fa4b9fc7","seasonId":"fa4b9fc7","organisationCode":"6f417b80","organisationId":"6f417b80"},"query":"query discoverOrganisationTeams($seasonCode: String!, $seasonId: ID!, $organisationCode: String!, $organisationId: ID!) {  discoverSeason(seasonID: $seasonCode) {    id    name    competition {      id      name      organisation {        id        name        logo {          sizes {            url            dimensions {              width              height              __typename            }            __typename          }          __typename        }        __typename      }      __typename    }    status {      name      value      __typename    }    grades {      id      name      __typename    }    __typename  }  tenantConfiguration {    label    competition {      ageGroups {        name        value        __typename      }      genders {        name        value        __typename      }      __typename    }    ...TenantContactRolesConfiguration    __typename  }  discoverTeams(filter: {seasonID: $seasonId, organisationID: $organisationId}) {    id    name    gender {      name      value      __typename    }    ageGroup {      name      value      __typename    }    grade {      id      name      __typename    }    __typename  }  discoverOrganisation(code: $organisationCode) {    ...OrganisationDetails    __typename  }}fragment OrganisationDetails on DiscoverOrganisation {  id  type  name  email  contactNumber  websiteUrl  address {    id    line1    suburb    postcode    state    country    __typename  }  logo {    sizes {      url      dimensions {        width        height        __typename      }      __typename    }    __typename  }  contacts {    id    firstName    lastName    position    email    phone    __typename  }  shopVisible  __typename}fragment TenantContactRolesConfiguration on TenantConfiguration {  contactRoles {    name    value    __typename  }  __typename}"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourteams)
    output = r.json()
    result=[]
    for team in output['data']['discoverTeams']:
        #if teamname in team['name']:
        result.append(team['id'])
        #print(team['id'])
    return result

def get_game(url,headers,impersonation,fixture):
    ourgames = {"operationName":"gameView","variables":{"gameId":fixture['id'],"gameStatisticsFilter":{"classification":"TOTAL"}},"query":"query gameView($gameId: ID!, $gameStatisticsFilter: GameStatisticsFilter!) {  discoverGame(gameID: $gameId) {    id    alias    away {      ...TeamFragment          }    home {      ...TeamFragment          }    result {      winner {        name        value              }      outcome {        name        value              }      home {        score        outcome {          name          value                  }        statistics {          count          type {            value                      }                  }        periods {          period {            label            value                      }          type          closureStatus          statistics {            count            type {              label              value                          }                      }                  }        gameOutcomeDescription        revisedTarget {          runs          overLimit                  }              }      away {        score        outcome {          name          value                  }        statistics {          count          type {            value                      }                  }        periods {          period {            label            value                      }          type          closureStatus          statistics {            count            type {              label              value                          }                      }                  }        revisedTarget {          runs          overLimit                  }              }          }    status {      name      value          }    round {      id      name      abbreviatedName      grade {        id        name        day {          name          value                  }        hideScores        season {          id          name          competition {            id            name            organisation {              ...OrganisationDetails                          }                      }                  }        gameEvents {          participantEvents {            type            label            shortName            value            pointValue            applicableTo            advanced                      }          periodEvents {            value                      }                  }        hasPeriodScores        periodScoresDisplayType {          name          value                  }        periods {          shortName          value                  }        playerPoints {          enforceTeamTotalCap          teamPlayerPointsCap          publicVisible                  }        bestPlayers {          max                  }        gameStatisticsConfiguration {          gameStatistics(filter: $gameStatisticsFilter) {            type            glossary {              default {                name                shortName                message                labelName                              }              scoring {                name                shortName                message                labelName                              }                          }            value            pointValue            applicableTo            required            max                      }                  }        lineupRemainsWhenGameStarted              }          }    date    dates    allocation {      time      dateTimeList {        date        time              }      court {        id        abbreviatedName        name        venue {          id          name          latitude          longitude          address          suburb          state          postcode                  }              }          }    statistics {      home {        ...GameViewGameTeamStatisticsFragment              }      away {        ...GameViewGameTeamStatisticsFragment              }      shared {        period {          label          shortName          value                  }        type        status        statistics {          count          type {            value                      }                  }        side        players {          playerID          teamID          role                  }        dismissalType        displayOrder              }          }       }  }fragment TeamFragment on DiscoverPossibleTeam {  ... on ProvisionalTeam {    name    pool {      id      name          }      }  ...DiscoverTeamFragment  }fragment DiscoverTeamFragment on DiscoverTeam {  id  name  season {    id    name    competition {      id      name          }      }  organisation {    id    name    type      }  playerPointsCap  }fragment OrganisationDetails on DiscoverOrganisation {  id  type  name  email  contactNumber  websiteUrl  address {    id    line1    suburb    postcode    state    country      }  shopVisible  }fragment GameViewGameTeamStatisticsFragment on DiscoverGameTeamStatistics {  players {    playerNumber    player {      ... on DiscoverParticipant {        id        profile {          id          firstName          lastName                  }        hasSeasonPermit              }      ... on DiscoverParticipantFillInPlayer {        id        profile {          id          firstName          lastName                  }        hasSeasonPermit              }      ... on DiscoverGamePermitFillInPlayer {        id        profile {          id          firstName          lastName                  }              }      ... on DiscoverRegularFillInPlayer {        id        name              }      ... on DiscoverAnonymousParticipant {        id        name        hasGamePermit        hasSeasonPermit              }          }    periodStatistics {      period {        label        shortName        value              }      type      statistics {       count        details {          value                  }              }      status      side      displayOrder          }    periods {      period {        label        shortName        value              }      overtimeSequenceNo      inGamePositions {        shortName              }          }    playerPoints    playerPosition {      positionType      shortName      order          }    captain {      name      shortName          }    lineupOrder      }  statistics {    count    type {      value      pointValue          }      }      }"}
    game = (curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourgames)).json()
    return game

def get_gamestats(game,teamname):
    if game['data']['discoverGame']['result'] is None:
        print ("No Result")
        stats = None
    elif game['data']['discoverGame']['result']['outcome']['name'] == "Forfeit":
        print ("HERE -> " + game['data']['discoverGame']['result']['outcome']['name'])
        stats = None
    else:
        if game['data']['discoverGame']['home']['name'] == teamname:
            stats = game['data']['discoverGame']['statistics']['home']
        else:
            stats = game['data']['discoverGame']['statistics']['away']
    return stats

def save_stats(df,path):
    df.to_parquet(path=path)
    
def create_bowlingstats(data)        :
    bowlingStats = data.groupby(['name','team']).agg(
        runs_incurred = ('RUNS','sum'),
        wides_bowled = ('WIDES','sum'),
        overs_bowled = ('OVERS','sum'),
        wickets_taken = ('WICKETS','sum'),
        no_balls_bowled = ('NO_BALLS','sum'),
        maidens = ('MAIDENS','sum'),
        games = ('round','count')
    )

    bowlingStats['economy'] = bowlingStats['runs_incurred'] / bowlingStats['overs_bowled']
    bowlingStats['extras'] = bowlingStats['wides_bowled'] + bowlingStats['no_balls_bowled']
    bowlingStats['extras_per_over'] = bowlingStats['extras'] / bowlingStats['overs_bowled']
    bowlingStats['runs_less_extras_per_over'] = (bowlingStats['runs_incurred'] - bowlingStats['extras']) / bowlingStats['overs_bowled']
    bowlingStats['overs_per_wicket'] = bowlingStats['overs_bowled'] / bowlingStats['wickets_taken']
    bowlingStats['runs_less_wickets_per_over'] = (bowlingStats['runs_incurred'] - (bowlingStats['wickets_taken'] * 3)) / bowlingStats['overs_bowled']

    return bowlingStats

def create_battingstats(data):
    battingStats = data.groupby(['name','team']).agg(
        runs = ('TOTAL_RUNS','sum'),
        fours = ('FOURS','sum'),
        sixes = ('SIXES','sum'),
        balls_faced = ('BALLS_FACED','sum'),
        strike_rate = ('STRIKE_RATE','mean'),
        games = ('round','count')
    )
    battingStats['runs_per_ball'] = battingStats['runs'] / battingStats['balls_faced']
    battingStats['fours_per_game'] = battingStats['fours'] / battingStats['games']

    return battingStats

def create_fieldingstats(data):
    fieldingStats = data.groupby(['name','team']).agg(
        catches = ('TOTAL_CATCHES','sum'),
        run_outs = ('TOTAL_RUN_OUTS','sum'),
        games = ('round','count')
    )

    return fieldingStats

def create_teamstats(data):
    teamStats = data.groupby(['round','gameOutcomeDiscription']).agg(
        runs = ('TOTAL_RUNS','sum'),
        no_balls_bowled = ('NO_BALLS','sum'),
        wides_bowled = ('WIDES','sum'),
        wickets_taken = ('WICKETS','sum'),
        players = ('name','count')
    )
    teamStats['extras_incurred'] = teamStats['wides_bowled'] + teamStats['no_balls_bowled']
    teamStats['extras_incurred_per_player'] = teamStats['extras_incurred'] / teamStats['players']

    return teamStats

def main(args=None):
    action = sys.argv[1] # The action the operator wants to perform: "get-stats" - get the stats from playhq and save the to a file "load-stats" - load the stats from a saved file(s)
    args = sys.argv[2:]
    options = "p:s:f:"
    long_options = ["path=","stat-type=","fiter-team="]
    path = None
    analysisType = None
    filter = None
    #args $ --path=  $ --stat-type= $ --filter-team=
    arguments, argvalues = getopt.getopt(args,options,long_options)
    for currentArg,currentArgValue in arguments:
        if currentArg in ("-p","-path"):
            path = currentArgValue
        if currentArg in ("-s","--stat-type"):
            analysisType = currentArgValue
        if currentArg in ("-f","--filter-team"):
            filter = currentArgValue

    if path is None:
        path = "./stats.pq"

    if analysisType is None:
        analysisType = "all"

    if action == 'get-stats':
        #ourTeam = '745da7d4'#'b2795a71'#'b1a24ffc' # '745da7d4'
        url = "https://api.playhq.com/graphql"
        headers = {"tenant":"new-zealand-cricket","Origin":"https://www.playhq.com"}
        impersonation = "chrome"
        #teamName = "HPCC U10 Boys Heat" #"HPCC U10 Boys Whirlwinds"
        allStats = []
        ourTeams = get_team(url,headers,impersonation)
        for ourTeam in ourTeams:
            #print(ourTeam)
            output = get_fixtures(url,headers,impersonation,ourTeam)

            print(output['data']['discoverTeam']['name'])
            teamName = output['data']['discoverTeam']['name']
            for round in output['data']['discoverTeamFixture']:
                print(round['name']  + " - "  +  round['grade']['name']  + " - " +  round['grade']['season']['name'])
                for fixture in round['fixture']['games']:
                    game = get_game(url,headers,impersonation,fixture)
                    if game['data']['discoverGame']['status']['value'] == 'FINAL':
                        gameStats = get_gamestats(game,teamName)
                        if gameStats is not None:
                            count = 0
                            ourstats = []
                            for stat in gameStats['players']:
                                if 'profile' in stat['player']:
                                    #if 'DID_NOT_BAT' not in stat['periodStatistics']['status']:
                                    player = stat['player']['profile']
                                    #print(player ['firstName'] + " " + player['lastName'])
                                    #print(json.dumps(stat['periodStatistics'],indent=2))
                                    data = {
                                        "name": player ['firstName'] + " " + player['lastName'],
                                        "team" : teamName,
                                        "round": round['name'],
                                        "season": round['grade']['season']['name'],
                                        "gameOutcomeDiscription":game['data']['discoverGame']['result']['home']['gameOutcomeDescription'],
                                    }
                                    for periodStats in stat['periodStatistics']:
                                    
                                        if 'status' in periodStats:
                                            if periodStats['status'] == 'DID_NOT_BAT':
                                                data['NOT_PLAYED'] = 1
                                        for periodStat in periodStats['statistics']:
                                            #print("  " + periodStat['details']['value'] + " : " + str(periodStat['count']))
                                            data[periodStat['details']['value']] = periodStat['count']
                                            count += 1
                                    ourstats.append(data)

                df = pd.DataFrame(ourstats).fillna(0)
                #df = df.fillna(0,inplace=True)
                allStats.append(df)
                ourstats.clear()


        combinedData = pd.concat(allStats).fillna(0)
        #combinedData = combinedData[combinedData.NOT_PLAYED != 1]
        pd.set_option('display.max_rows', None)
        save_stats(combinedData,path)

    if action == 'load-stats':
        combinedData = pd.read_parquet(path)
        #####
        # Create the statistics
        bowlingStats = create_bowlingstats(combinedData)
        battingStats = create_battingstats(combinedData)
        fieldingStats = create_fieldingstats(combinedData)
        teamStats = create_teamstats(combinedData)
        
        print(" ")
        if analysisType.lower() == 'raw':
            save_stats(combinedData,"./stats.pq")
            print(combinedData.round(1))
        
        elif analysisType.lower() == 'bowling':
            print(bowlingStats.round(1).sort_values('extras_per_over', ascending=True))
            wicket_takers = bowlingStats.loc[bowlingStats['overs_per_wicket'] <= 3]
            print_analysis("Likely to take a wicket each game",wicket_takers.index.to_list())
            minimal_extras = bowlingStats.loc[bowlingStats['extras_per_over'] <= 2]
            print_analysis("Minimises extras",minimal_extras.index.to_list())
            gets_hit = bowlingStats.loc[bowlingStats['runs_less_extras_per_over'] >= 4]
            gets_hit_after_extras = gets_hit.loc[gets_hit['extras_per_over'] >= 6]
            print_analysis("Likely to get hit",gets_hit.index.to_list())
            effective_bowing = bowlingStats.loc[bowlingStats['runs_less_wickets_per_over'] <= 6]
            print_analysis("Most effective bowlers",effective_bowing.index.to_list())
        
        elif analysisType.lower() == 'batting':
            print(battingStats.round(1).sort_values('strike_rate', ascending=False))
            hits_fours = battingStats.loc[battingStats['fours_per_game'] >= 1]
            print_analysis("Hits fours",hits_fours.index.to_list())
            hits_runs = battingStats.loc[battingStats['strike_rate'] >= 50]
            print_analysis("Regular scoring",hits_runs.index.to_list())
        
        elif analysisType.lower() == 'fielding':
            print (fieldingStats.round(1))
        
        elif analysisType.lower() == 'mvp':
            points = pd.DataFrame(columns = ['batting','bowling','fielding','total'])
            points['batting'] = battingStats['runs']
            points['bowling'] = bowlingStats['wickets_taken'] * 10
            points['fielding'] = fieldingStats['catches'] * 5
            points['total'] = points['batting'] + points['bowling'] + points['fielding']
            print(points.sort_values('total', ascending=False))


if __name__ == "__main__":
    main()